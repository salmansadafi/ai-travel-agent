# ✈️🧳 AI Travel Agent - Powered by LangGraph: A Practical Use Case 🌍
Welcome to the AI Travel Agent repository! This project demonstrates how to leverage LangGraph for building a smart travel assistant that uses multiple language models (LLMs) to handle tasks such as finding flights, booking hotels, and sending personalized emails. The agent is designed to interact with users, invoke necessary tools, and provide a seamless travel planning experience.

## **Features**

- **Stateful Interactions**: The agent remembers user interactions and continues from where it left off, ensuring a smooth user experience.
- **Human-in-the-Loop**: Users have control over critical actions, like reviewing travel plans before emails are sent.
- **Dynamic LLM Usage**: The agent intelligently switches between different LLMs for various tasks, like tool invocation and email generation.
- **Email Automation**: Automatically generates and sends detailed travel plans to users via email.

## Getting Started
Install Python 3.11 and Poetry, clone the repository, and install the project dependencies:

```powershell
git clone https://github.com/nirbar1985/ai-travel-agent.git
cd ai-travel-agent
poetry install --sync
```

If Poetry is not installed, follow the [official Poetry installation instructions](https://python-poetry.org/docs/#installation).

## **Store Your API Keys**

1. Copy `.env.example` to `.env` in the root directory of the project.
2. Add your API keys and environment variables to the `.env` file:
    ```plaintext
    OPENROUTER_API_KEY=your_openrouter_api_key
    OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
    OPENROUTER_MODEL=deepseek/deepseek-v4.1-flash
    SERPAPI_API_KEY=your_serpapi_api_key
    SENDGRID_API_KEY=your_sendgrid_api_key  # optional; only for email sending

    # Observability variables
    LANGCHAIN_TRACING_V2=false
    LANGCHAIN_API_KEY=your_langchain_api_key  # optional
    LANGCHAIN_PROJECT=ai_travel_agent
    ```

OpenRouter is used through the OpenAI-compatible API. Obtain an OpenRouter key at https://openrouter.ai/keys. Flight and hotel searches require a **SerpAPI** key at https://serpapi.com/manage-api-key; a Serper.dev key is not interchangeable. SendGrid is only needed if you use the email feature. LangSmith tracing is optional and disabled by default.

### How to Run the Chatbot
Create `.env` from the example and add your API keys:

```powershell
Copy-Item .env.example .env
```

Start Streamlit from the repository folder:

```powershell
poetry run streamlit run app.py --server.port 8502
```

Open `http://localhost:8502` in your browser. To stop the app, press `Ctrl+C` in the terminal.
Port `8502` avoids colliding with another local Streamlit app using the default port.

### Troubleshooting

- **Missing API key:** confirm `OPENROUTER_API_KEY` and `SERPAPI_API_KEY` are set in `.env`, then restart the app. OpenRouter is required for the assistant; SerpAPI is required for flight and hotel searches.
- **Search rejected or quota reached:** check that the SerpAPI key is active and that the account has remaining quota. The app reports these conditions without exposing the key.
- **No results or invalid dates:** use dates today or later in `YYYY-MM-DD` format; the return/check-out date must be after the outbound/check-in date.
- **Email sending fails:** email is optional. Configure `SENDGRID_API_KEY` and use a sender address verified by SendGrid.
- The Mermaid graph and raw tool-call arguments are not part of the application UI; the terminal only needs to show Streamlit's local address and any actionable errors.

### Using the Chatbot
Once launched, simply enter your travel request. For example:
> I want to travel to Amsterdam from Madrid from October 1st to 7th. Find me flights and 4-star hotels.


![photo1](https://github.com/user-attachments/assets/eb12d697-a445-4b13-b084-d2052f91d7bc)

The chatbot will generate results that include logos and links for easy navigation.

> **Note**: The data is fetched via Google Flights and Google Hotels APIs. There’s no affiliation or promotion of any particular brand.


#### Example Outputs

- Flight and hotel options with relevant logos and links for easy reference:

![photo2](https://github.com/user-attachments/assets/741e010c-22cf-4d31-a518-441b076ec58f)

![photo3](https://github.com/user-attachments/assets/a29173c7-852d-41ab-b3fe-94e6cca83c78)


#### Email Integration
The email integration is implemented using the **human-in-the-loop** feature, allowing you to stop the agent execution and return control back to the user, providing flexibility in managing the travel data before sending it via email.

![photo4](https://github.com/user-attachments/assets/53775c87-7881-40c3-9b23-2885ed020e46)

- Travel data formatted in HTML, delivered straight to your inbox:
![photo5](https://github.com/user-attachments/assets/02641ce1-b303-4020-9849-7d77f596a6ba)
![photo6](https://github.com/user-attachments/assets/1c3d8a35-148d-4144-829a-b1db6e3b3dde)

## Learn More
For a detailed explanation of the underlying technology, check out the full article on Medium:
[Building Production-Ready AI Agents with LangGraph: A Real-Life Use Case](https://medium.com/cyberark-engineering/building-production-ready-ai-agents-with-langgraph-a-real-life-use-case-7bda34c7f4e4))

## License
Distributed under the MIT License. See LICENSE.txt for more information.
