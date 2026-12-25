"""Unit tests for Amazon SNS notification service & mock adapter (stdlib unittest)."""

from __future__ import annotations

import json
import os
import sys
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from sns_service import (  # noqa: E402
    Boto3SNSNotificationAdapter,
    LocalNotificationAdapter,
    NotificationService,
    NotificationValidationError,
    build_lifecycle_notifications,
    validate_notification_payload,
)


class FakeSNSClient:
    def __init__(self):
        self.published = []

    def publish(self, **kwargs):
        self.published.append(kwargs)
        return {"MessageId": f"fake-aws-id-{len(self.published)}"}


class TestSNSNotificationModule(unittest.TestCase):
    def setUp(self):
        self.order = {
            "id": 101,
            "orderNumber": "ORD-ABC123",
            "customerId": 1,
            "restaurantId": 2,
            "restaurantName": "Punjab Dhaba",
            "restaurantAddress": "Banjara Hills, Hyderabad",
            "deliveryAddress": "Jubilee Hills, Hyderabad",
            "total": 499.50,
        }
        self.delivery = {
            "partnerId": 3,
            "partnerName": "Rohan Verma",
        }

    def test_validation_rejects_invalid_event_and_role(self):
        with self.assertRaises(NotificationValidationError):
            validate_notification_payload({
                "eventType": "UNKNOWN_EVENT",
                "recipientRole": "CUSTOMER",
                "subject": "Hi",
                "message": "Body",
                "orderId": 1,
            })
        with self.assertRaises(NotificationValidationError):
            validate_notification_payload({
                "eventType": "ORDER_PLACED",
                "recipientRole": "ADMIN_HACKER",
                "subject": "Hi",
                "message": "Body",
                "orderId": 1,
            })

    def test_all_lifecycle_events_produce_expected_recipients(self):
        expected_roles = {
            "PLACED": {"CUSTOMER", "RESTAURANT"},
            "ACCEPTED": {"CUSTOMER", "RESTAURANT"},
            "REJECTED": {"CUSTOMER"},
            "CANCELLED": {"CUSTOMER", "RESTAURANT"},
            "PREPARING": {"CUSTOMER", "RESTAURANT"},
            "READY_FOR_PICKUP": {"CUSTOMER", "DELIVERY_PARTNER"},
            "ASSIGNED": {"CUSTOMER", "DELIVERY_PARTNER"},
            "PICKED_UP": {"CUSTOMER", "DELIVERY_PARTNER"},
            "DELIVERED": {"CUSTOMER", "DELIVERY_PARTNER"},
        }
        for event, roles in expected_roles.items():
            notes = build_lifecycle_notifications(event, self.order, self.delivery)
            self.assertEqual({n["recipientRole"] for n in notes}, roles, f"Failed for {event}")

    def test_local_mock_adapter_records_simulated_flag(self):
        captured = []
        adapter = LocalNotificationAdapter(persist_hook=captured.append)
        svc = NotificationService(adapter=adapter)
        results = svc.notify_event("PLACED", self.order)
        self.assertEqual(len(results), 2)
        self.assertEqual(len(captured), 2)
        for r in results:
            self.assertTrue(r["simulated"])
            self.assertEqual(r["channel"], "LOCAL_MOCK")
            self.assertEqual(r["deliveryStatus"], "RECORDED_LOCALLY")

    def test_boto3_adapter_publishes_structured_json_with_attributes(self):
        fake = FakeSNSClient()
        adapter = Boto3SNSNotificationAdapter(
            topic_arn="arn:aws:sns:ap-south-1:123456789012:nextgen-food-order-events",
            region_name="ap-south-1",
            client=fake,
        )
        svc = NotificationService(adapter=adapter)
        results = svc.notify_event("DELIVERED", self.order, self.delivery)
        self.assertEqual(len(results), 2)
        self.assertEqual(len(fake.published), 2)
        first = fake.published[0]
        self.assertEqual(first["MessageStructure"], "json")
        self.assertIn("recipientRole", first["MessageAttributes"])
        parsed_body = json.loads(first["Message"])
        self.assertIn("default", parsed_body)
        for key in ("default", "email", "sqs", "http", "https", "lambda"):
            self.assertIn(key, parsed_body)
            self.assertIsInstance(parsed_body[key], str)
        self.assertEqual(json.loads(parsed_body["sqs"])["eventType"], "ORDER_DELIVERED")
        self.assertEqual(results[0]["simulated"], False)
        self.assertEqual(results[0]["channel"], "AWS_SNS")
        self.assertEqual(results[0]["deliveryStatus"], "PUBLISHED_TO_SNS")


if __name__ == "__main__":
    unittest.main()
