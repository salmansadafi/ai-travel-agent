# pylint: disable = invalid-name
import json
import logging
import os
import re
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage, ToolMessage

from agents.agent import Agent

logger = logging.getLogger(__name__)
PERSIAN_TEXT_RE = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]')
TOOL_ERROR_MESSAGES = {
    'missing_api_key': 'کلید SerpAPI تنظیم نشده است. مقدار SERPAPI_API_KEY را در فایل .env وارد و برنامه را دوباره اجرا کنید.',
    'api_key_rejected': 'SerpAPI کلید یا دسترسی حساب را نپذیرفت. کلید و وضعیت حساب را بررسی کنید.',
    'api_quota': 'سهمیه یا محدودیت درخواست‌های SerpAPI تمام شده است. وضعیت حساب را بررسی کنید.',
    'invalid_dates': 'تاریخ‌ها معتبر نیستند. تاریخ رفت باید امروز یا بعد از آن باشد و تاریخ برگشت بعد از تاریخ رفت قرار بگیرد.',
    'invalid_airport': 'کد فرودگاه باید یک کد معتبر سه‌حرفی IATA باشد؛ برای نمونه، IST یا MAD.',
    'invalid_location': 'برای جست‌وجوی هتل، مقصد یا نام منطقه را وارد کنید.',
    'no_results': 'برای این مقصد و تاریخ‌ها نتیجه‌ای پیدا نشد. تاریخ‌ها یا مقصد را تغییر دهید.',
    'http_error': 'سرویس جست‌وجو درخواست را نپذیرفت. تنظیمات یا وضعیت SerpAPI را بررسی کنید.',
    'request_error': 'اتصال به سرویس جست‌وجو ناموفق بود. اتصال اینترنت و وضعیت SerpAPI را بررسی کنید.',
    'invalid_tool': 'درخواست جست‌وجو نامعتبر بود. دوباره با مبدأ، مقصد و تاریخ‌های روشن امتحان کنید.',
}


def is_persian_text(text):
    return isinstance(text, str) and bool(PERSIAN_TEXT_RE.search(text))


def populate_envs(sender_email, receiver_email, subject):
    os.environ['FROM_EMAIL'] = sender_email
    os.environ['TO_EMAIL'] = receiver_email
    os.environ['EMAIL_SUBJECT'] = subject


def send_email(sender_email, receiver_email, subject, thread_id):
    try:
        populate_envs(sender_email, receiver_email, subject)
        config = {'configurable': {'thread_id': thread_id}}
        st.session_state.agent.graph.invoke(None, config=config)
        st.success('ایمیل با موفقیت ارسال شد.')
        # Clear session state
        for key in ['travel_info', 'thread_id']:
            st.session_state.pop(key, None)
    except Exception as e:
        logger.exception('Email sending failed.')
        st.error(f'ارسال ایمیل ناموفق بود: {e}')


def initialize_agent():
    if 'agent' not in st.session_state:
        try:
            st.session_state.agent = Agent()
        except RuntimeError as error:
            st.error(f'پیکربندی برنامه ناقص است: {error}')
            st.stop()


def _flight_summary(flight):
    segments = flight.get('flights', [])
    if not segments:
        return 'Flight details are unavailable.'

    first = segments[0]
    last = segments[-1]
    departure = first.get('departure_airport', {})
    arrival = last.get('arrival_airport', {})
    airlines = ', '.join(dict.fromkeys(
        segment.get('airline', '') for segment in segments if segment.get('airline')
    ))
    flight_numbers = ', '.join(
        segment.get('flight_number', '') for segment in segments if segment.get('flight_number')
    )
    summary = (
        f"**{departure.get('name', departure.get('id', 'Departure'))} → "
        f"{arrival.get('name', arrival.get('id', 'Arrival'))}**  \n"
        f"{airlines or 'Airline unavailable'}"
    )
    if flight_numbers:
        summary += f' · {flight_numbers}'
    if departure.get('time') and arrival.get('time'):
        summary += f"  \n{departure['time']} → {arrival['time']}"
    if flight.get('total_duration'):
        summary += f" · {flight['total_duration']} min"
    if flight.get('price') is not None:
        summary += f"  \n**Price:** ${flight['price']}"
    return summary


def _render_flight_leg(flight):
    segments = flight.get('flights', [])
    if segments and segments[0].get('airline_logo'):
        st.image(segments[0]['airline_logo'], width=70)
    st.markdown(_flight_summary(flight))


def _tool_error_text(data, is_rtl):
    if not isinstance(data, dict) or not data.get('error'):
        return None
    code = data.get('code')
    if is_rtl and code in TOOL_ERROR_MESSAGES:
        return TOOL_ERROR_MESSAGES[code]
    return data['error']


def _message_has_tool_error(message):
    try:
        data = json.loads(message.content)
    except (TypeError, json.JSONDecodeError):
        return False
    return isinstance(data, dict) and bool(data.get('error'))


def _render_flight_results(data, is_rtl=False):
    st.subheader('✈️ گزینه‌های پرواز' if is_rtl else '✈️ Flight options')
    if isinstance(data, str):
        st.warning(data)
        return
    error_text = _tool_error_text(data, is_rtl)
    if error_text:
        st.warning(error_text)
        return

    trip_options = data.get('trip_options', [])
    if trip_options:
        st.caption(
            'هر گزینهٔ برگشت در همان کارت با پرواز رفت مرتبط است.'
            if is_rtl else
            'Each return option is matched to the outbound flight in the same card.'
        )
        for index, trip in enumerate(trip_options, start=1):
            with st.container(border=True):
                title = 'گزینهٔ کامل سفر' if is_rtl else 'Complete trip option'
                st.markdown(f'#### {title} {index}')
                outbound_col, return_col = st.columns(2)
                with outbound_col:
                    st.markdown('**رفت**' if is_rtl else '**Outbound**')
                    _render_flight_leg(trip.get('outbound_flight', {}))
                with return_col:
                    st.markdown('**برگشت**' if is_rtl else '**Return**')
                    returns = trip.get('return_flights', [])
                    if returns:
                        _render_flight_leg(returns[0])
                        if len(returns) > 1:
                            more_choices = 'گزینهٔ دیگر برای برگشت' if is_rtl else 'more return choices'
                            with st.expander(f'{len(returns) - 1} {more_choices}'):
                                for flight in returns[1:]:
                                    _render_flight_leg(flight)
                                    st.divider()
                    else:
                        st.warning(
                            trip.get(
                                'warning',
                                'برای این پرواز، گزینهٔ برگشتی پیدا نشد.'
                                if is_rtl else
                                'No return flight was found for this outbound option.'
                            )
                        )
        return

    outbound_flights = data.get('outbound_flights', [])
    if outbound_flights:
        for index, flight in enumerate(outbound_flights, start=1):
            label = 'گزینهٔ رفت' if is_rtl else 'Outbound option'
            st.markdown(f'**{label} {index}**')
            _render_flight_leg(flight)
            st.divider()
    else:
        st.info('گزینه‌ای برای پرواز پیدا نشد.' if is_rtl else 'No flight options were returned.')


def _hotel_image(hotel):
    if hotel.get('thumbnail'):
        return hotel['thumbnail']
    for image in hotel.get('images', []):
        if isinstance(image, dict):
            url = image.get('thumbnail') or image.get('original_image')
            if url:
                return url
    return None


def _render_hotel_results(hotels, is_rtl=False):
    st.subheader('🏨 گزینه‌های هتل' if is_rtl else '🏨 Hotel options')
    if isinstance(hotels, str):
        st.warning(hotels)
        return
    error_text = _tool_error_text(hotels, is_rtl)
    if error_text:
        st.warning(error_text)
        return
    if not hotels:
        st.info('گزینه‌ای برای هتل پیدا نشد.' if is_rtl else 'No hotel options were returned.')
        return

    columns = st.columns(2)
    for index, hotel in enumerate(hotels):
        with columns[index % len(columns)]:
            with st.container(border=True):
                image = _hotel_image(hotel)
                if image:
                    st.image(image, use_column_width=True)
                hotel_label = 'هتل' if is_rtl else 'Hotel'
                st.markdown(f"### {hotel.get('name', hotel_label)}")
                rating = hotel.get('overall_rating')
                if rating is not None:
                    reviews = hotel.get('reviews')
                    review_text = f' · {reviews:,} reviews' if isinstance(reviews, int) else ''
                    st.write(f'⭐ {rating}/5{review_text}')
                rate = hotel.get('rate_per_night', {})
                total = hotel.get('total_rate', {})
                nightly = rate.get('lowest') if isinstance(rate, dict) else None
                total_price = total.get('lowest') if isinstance(total, dict) else None
                if nightly:
                    st.write(f'**هر شب:** {nightly}' if is_rtl else f'**Per night:** {nightly}')
                if total_price:
                    st.write(f'**مجموع اقامت:** {total_price}' if is_rtl else f'**Total stay:** {total_price}')
                coordinates = hotel.get('gps_coordinates', {})
                if coordinates.get('latitude') is not None and coordinates.get('longitude') is not None:
                    map_url = (
                        'https://www.google.com/maps/search/?api=1&query='
                        f'{coordinates["latitude"]},{coordinates["longitude"]}'
                    )
                    st.link_button('مشاهدهٔ موقعیت' if is_rtl else 'View location', map_url)


def _render_tool_results(messages, is_rtl=False):
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        try:
            data = json.loads(message.content)
        except (TypeError, json.JSONDecodeError):
            data = message.content
        if message.name == 'flights_finder':
            _render_flight_results(data, is_rtl)
        elif message.name == 'hotels_finder':
            _render_hotel_results(data, is_rtl)


def render_custom_css(user_input=''):
    is_rtl = is_persian_text(user_input)
    direction = 'rtl' if is_rtl else 'ltr'
    alignment = 'right' if is_rtl else 'left'
    st.markdown(
        f'''
        <style>
        .main-title {{
            font-size: 2.5em;
            color: #333;
            text-align: center;
            margin-bottom: 0.5em;
            font-weight: bold;
        }}
        .sub-title {{
            font-size: 1.2em;
            color: #333;
            text-align: {alignment};
            margin-bottom: 0.5em;
            direction: {direction};
        }}
        .center-container {{
            display: flex;
            flex-direction: column;
            align-items: center;
            width: 100%;
        }}
        .query-box {{
            width: 80%;
            max-width: 600px;
            margin-top: 0.5em;
            margin-bottom: 1em;
        }}
        .query-container {{
            width: 80%;
            max-width: 600px;
            margin: 0 auto;
        }}
        div[data-testid="stAppViewContainer"],
        .stApp, .stApp > div, .stMain, .stMarkdownContainer, .stTextArea textarea, .stTextInput input, .stSelectbox div, .stRadio div {{
            direction: {direction};
            text-align: {alignment};
        }}
        .stTextArea textarea, .stTextInput input {{
            text-align: {alignment};
        }}
        </style>
        ''', unsafe_allow_html=True)


def render_ui():
    is_rtl = is_persian_text(st.session_state.get('query', ''))
    st.markdown('<div class="center-container">', unsafe_allow_html=True)
    st.markdown('<div class="main-title">✈️🌍 AI Travel Agent 🏨🗺️</div>', unsafe_allow_html=True)
    st.markdown('<div class="query-container">', unsafe_allow_html=True)
    sub_title = 'درخواست سفر خود را بنویسید و اطلاعات پرواز و هتل را دریافت کنید:'
    if not is_rtl:
        sub_title = 'Enter your travel query and get flight and hotel information:'

    st.markdown(f'<div class="sub-title">{sub_title}</div>', unsafe_allow_html=True)
    with st.form(key='travel_query_form'):
        user_input = st.text_area(
            'Travel Query / درخواست سفر',
            height=200,
            key='query',
            placeholder='Type your travel query here... / توضیح سفر خود را اینجا بنویسید...',
        )
        submitted = st.form_submit_button('Get Travel Information / دریافت اطلاعات سفر')
    st.markdown('</div>', unsafe_allow_html=True)
    st.sidebar.image('images/ai-travel.png', caption='AI Travel Assistant')

    return user_input, submitted


def process_query(user_input):
    if user_input:
        try:
            st.session_state.pop('travel_info', None)
            thread_id = str(uuid.uuid4())
            st.session_state.thread_id = thread_id

            messages = [HumanMessage(content=user_input)]
            config = {'configurable': {'thread_id': thread_id}}

            is_rtl = is_persian_text(user_input)
            progress_text = 'در حال جست‌وجوی پرواز و هتل...' if is_rtl else 'Searching for flights and hotels...'
            with st.spinner(progress_text):
                result = st.session_state.agent.graph.invoke({'messages': messages}, config=config)

            tool_messages = [
                message for message in result['messages'] if isinstance(message, ToolMessage)
            ]
            has_tool_errors = any(_message_has_tool_error(message) for message in tool_messages)
            st.subheader('اطلاعات سفر' if is_rtl else 'Travel Information')
            final_message = result['messages'][-1]
            if has_tool_errors:
                status = (
                    'بعضی از جست‌وجوها انجام نشدند؛ جزئیات خطا و هر نتیجهٔ موفق در ادامه آمده است.'
                    if is_rtl else
                    'Some searches failed. The error and any successful results are shown below.'
                )
                st.warning(status)
            else:
                if is_persian_text(final_message.content):
                    st.markdown(f"<div dir='rtl' style='text-align: right;'>{final_message.content}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(final_message.content)
            _render_tool_results(result['messages'], is_rtl)

            if has_tool_errors:
                st.session_state.pop('travel_info', None)
            else:
                st.session_state.travel_info = final_message.content

        except Exception as e:
            logger.exception('Travel query failed.')
            error_message = f'خطا در اجرای درخواست: {e}' if is_persian_text(user_input) else f'Error: {e}'
            st.error(error_message)
    else:
        st.error('Please enter a travel query.')


def render_email_form():
    send_email_option = st.radio('Do you want to send this information via email?', ('No', 'Yes'))
    if send_email_option == 'Yes':
        with st.form(key='email_form'):
            sender_email = st.text_input('Sender Email')
            receiver_email = st.text_input('Receiver Email')
            subject = st.text_input('Email Subject', 'Travel Information')
            submit_button = st.form_submit_button(label='Send Email')

        if submit_button:
            if sender_email and receiver_email and subject:
                send_email(sender_email, receiver_email, subject, st.session_state.thread_id)
            else:
                st.error('Please fill out all email fields.')


def main():
    initialize_agent()
    render_custom_css(st.session_state.get('query', ''))
    if not os.getenv('SERPAPI_API_KEY'):
        st.warning(
            'برای جست‌وجوی پرواز و هتل، SERPAPI_API_KEY را در فایل .env تنظیم کنید.'
            if is_persian_text(st.session_state.get('query', '')) else
            'Set SERPAPI_API_KEY in .env to enable flight and hotel searches.'
        )
    user_input, submitted = render_ui()

    if submitted:
        process_query(user_input)

    if 'travel_info' in st.session_state:
        render_email_form()


if __name__ == '__main__':
    main()
