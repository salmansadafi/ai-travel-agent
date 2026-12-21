import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from langchain_core.messages import HumanMessage, ToolMessage

from agents.agent import Agent


class AgentErrorHandlingTests(unittest.TestCase):
    def test_tool_error_forces_follow_up_without_tools(self):
        agent = Agent.__new__(Agent)
        agent._llm = Mock()
        agent._tools_llm = Mock()
        tool_error = ToolMessage(
            content='{"error":"quota reached","code":"api_quota"}',
            tool_call_id='call-1',
            name='flights_finder',
        )
        state = {'messages': [HumanMessage(content='Find a flight'), tool_error]}

        agent.call_tools_llm(state)

        agent._llm.invoke.assert_called_once()
        agent._tools_llm.invoke.assert_not_called()

    @patch.dict(os.environ, {'SENDGRID_API_KEY': ''})
    def test_email_sender_fails_explicitly_without_api_key(self):
        agent = Agent.__new__(Agent)
        state = {'messages': [HumanMessage(content='Travel plan')]}

        with self.assertRaisesRegex(RuntimeError, 'SENDGRID_API_KEY'):
            agent.email_sender(state)

    @patch.dict(os.environ, {
        'SENDGRID_API_KEY': 'test-key',
        'FROM_EMAIL': 'sender@example.com',
        'TO_EMAIL': 'recipient@example.com',
        'EMAIL_SUBJECT': 'Travel plan',
    })
    @patch('agents.agent.SendGridAPIClient')
    @patch('agents.agent.ChatOpenAI')
    def test_email_sender_does_not_swallow_provider_failure(self, chat_openai, sendgrid):
        agent = Agent.__new__(Agent)
        agent._llm = Mock()
        chat_openai.return_value.invoke.return_value = SimpleNamespace(content='<html></html>')
        sendgrid.return_value.send.return_value = SimpleNamespace(status_code=400)
        state = {'messages': [HumanMessage(content='Travel plan')]}

        with self.assertRaisesRegex(RuntimeError, 'HTTP 400'):
            agent.email_sender(state)


if __name__ == '__main__':
    unittest.main()
