"""The links on the pages a customer sees when a PayPal payment is cancelled or fails: back to check and pay, or
to another payment method."""

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db

PAGES = [
    reverse("paypal:payment_cancelled"),
    reverse("paypal:capture_payment") + "?token=unknown",  # shows the error page
]


@pytest.fixture
def shop_client(client: Client) -> Client:
    call_command("lfs_init")
    return client


@pytest.mark.parametrize("url", PAGES)
def test_leads_back_to_check_and_pay(shop_client, url):
    """It used to open the one page checkout, which django-lfs has removed."""
    response = shop_client.get(url)

    assert f'href="{reverse("lfs_checkout_check_and_pay")}"' in response.content.decode()


@pytest.mark.parametrize("url", PAGES)
def test_offers_another_payment_method(shop_client, url):
    response = shop_client.get(url)

    assert f'href="{reverse("lfs_checkout_payment_and_shipping")}"' in response.content.decode()
