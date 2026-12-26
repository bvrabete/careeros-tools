import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from careeros_tools.gmail_client import iter_messages
from careeros_tools.jd_screenshot_intake import process_message, source_links


def encoded(data):
    return base64.urlsafe_b64encode(data).decode().rstrip('=')


def sample_message():
    return {
        'id': 'test-message',
        'threadId': 'thread',
        'payload': {
            'mimeType': 'multipart/mixed',
            'headers': [{'name': 'Subject', 'value': 'JOB: Screenshot'}],
            'parts': [
                {
                    'mimeType': 'multipart/alternative',
                    'parts': [
                        {
                            'mimeType': 'text/plain',
                            'body': {
                                'data': encoded(
                                    b'https://www.linkedin.com/jobs/view/123/?tracking=x'
                                )
                            },
                        },
                        {
                            'mimeType': 'text/html',
                            'body': {
                                'data': encoded(
                                    b'<a href="https://www.linkedin.com/jobs/view/123/'
                                    b'?x=y&amp;z=1">link</a>'
                                )
                            },
                        },
                    ],
                },
                {
                    'filename': 'screenshot.png',
                    'mimeType': 'image/png',
                    'body': {'attachmentId': 'attachment'},
                },
                {
                    'filename': 'screenshot2.jpg',
                    'mimeType': 'image/jpeg',
                    'body': {'data': encoded(b'image2')},
                },
            ],
        },
    }


class IntakeTests(unittest.TestCase):
    def test_links_and_attachment_idempotence(self):
        service = Mock()
        service.users().messages().attachments().get().execute.return_value = {
            'data': encoded(b'image1')
        }
        message = sample_message()
        self.assertEqual(
            source_links(service, message),
            ['https://www.linkedin.com/jobs/view/123/'],
        )
        with tempfile.TemporaryDirectory() as work, patch(
            'careeros_tools.jd_screenshot_intake.bytes_to_text',
            return_value='OCR text',
        ) as ocr:
            output = Path(work)
            self.assertEqual(process_message(service, message, output), 2)
            self.assertEqual(process_message(service, message, output), 0)
            self.assertEqual(ocr.call_count, 2)
            self.assertEqual(ocr.call_args_list[0].args[0], b'image1')
            self.assertEqual(ocr.call_args_list[1].args[0], b'image2')
            self.assertEqual(len(list(output.glob('*.txt'))), 2)
            for path in output.glob('*.json'):
                self.assertEqual(
                    json.loads(path.read_text())['source_urls'],
                    ['https://www.linkedin.com/jobs/view/123/'],
                )

    def test_pagination(self):
        service = Mock()
        api = service.users().messages()
        api.list().execute.side_effect = [
            {'messages': [{'id': 'one'}], 'nextPageToken': 'next'},
            {'messages': [{'id': 'two'}]},
        ]
        api.get().execute.side_effect = [{'id': 'one'}, {'id': 'two'}]
        self.assertEqual([x['id'] for x in iter_messages(service)], ['one', 'two'])

    def test_empty_ocr_is_retryable(self):
        service = Mock()
        service.users().messages().attachments().get().execute.return_value = {
            'data': encoded(b'image1')
        }
        with tempfile.TemporaryDirectory() as work, patch(
            'careeros_tools.jd_screenshot_intake.bytes_to_text',
            return_value='',
        ):
            with self.assertRaises(ValueError):
                process_message(service, sample_message(), Path(work))
            self.assertEqual(list(Path(work).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
