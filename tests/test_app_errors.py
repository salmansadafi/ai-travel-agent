import unittest

from langchain_core.messages import ToolMessage

from app import _message_has_tool_error, _tool_error_text


class AppToolErrorTests(unittest.TestCase):
    def test_error_results_are_detected_and_localized(self):
        message = ToolMessage(
            content='{"error":"quota reached","code":"api_quota"}',
            tool_call_id='call-1',
            name='flights_finder',
        )
        self.assertTrue(_message_has_tool_error(message))
        self.assertIn('سهمیه', _tool_error_text(
            {'error': 'quota reached', 'code': 'api_quota'}, True
        ))

    def test_successful_tool_results_are_not_errors(self):
        message = ToolMessage(
            content='{"outbound_flights":[]}',
            tool_call_id='call-2',
            name='flights_finder',
        )
        self.assertFalse(_message_has_tool_error(message))


if __name__ == '__main__':
    unittest.main()
