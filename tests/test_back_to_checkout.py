"""The "back to the checkout" link on the pages a customer sees when a PayPal payment is cancelled or fails."""

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.fixture
def shop_client(client: Client) -> Client:
    call_command("lfs_init")
    return client


@pytest.mark.parametrize(
    "url",
    [
        reverse("paypal:payment_cancelled"),
        reverse("paypal:capture_payment") + "?token=unknown",  # shows the error page
    ],
)
def test_back_to_the_checkout_leads_into_the_checkout_in_steps(shop_client, url):
    """It used to open the one page checkout, which django-lfs has removed."""
    response = shop_client.get(url)

    assert f'href="{reverse("lfs_checkout_dispatcher")}"' in response.content.decode()
