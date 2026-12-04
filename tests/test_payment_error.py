"""When PayPal fails, the customer is redirected to the error page instead of getting it as the answer to the form
they sent: reloading the page must not start the payment again, and the address must match the page."""

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from lfs.catalog.models import Product
from lfs.customer.models import Customer
from lfs.payment.models import PaymentMethod
from lfs_paypal.models import PayPalPayment

pytestmark = pytest.mark.django_db


def paypal_answers(mocker, token_status: int = 200, order_status: int = 201) -> None:
    """Fake PayPal's API (an external service): the token request and the order or capture request."""

    def post(url: str, **kwargs):
        if url.endswith("/v1/oauth2/token"):
            return mocker.Mock(
                status_code=token_status,
                text="{}",
                json=lambda: {"access_token": "token"},
            )
        return mocker.Mock(status_code=order_status, text="{}", json=lambda: {})

    mocker.patch("requests.post", side_effect=post)


@pytest.fixture
def paypal_client(client: Client) -> Client:
    """A customer with a product in the cart and PayPal as the payment method, on the check and pay step."""
    call_command("lfs_init")
    product = Product.objects.create(
        name="Board", slug="board", sku="B1", price=37.88, active=True
    )
    client.post(
        reverse("lfs_add_to_cart"),
        {"product_id": product.id, "quantity": 1, "action": "add-to-cart"},
    )
    client.get(reverse("lfs_checkout_addresses"))
    customer = Customer.objects.get(session=client.session.session_key)
    customer.selected_payment_method = PaymentMethod.objects.create(
        name="PayPal", module="lfs_paypal.processor.PayPalProcessor", active=True
    )
    customer.save()
    return client


@pytest.mark.parametrize(
    "token_status, order_status",
    [
        (401, 201),  # no token, e.g. wrong credentials
        (200, 422),  # PayPal refuses the order
    ],
)
def test_a_failed_start_of_the_payment_redirects_to_the_error_page(
    paypal_client, mocker, token_status, order_status
):
    paypal_answers(mocker, token_status, order_status)

    response = paypal_client.post(
        reverse("lfs_checkout_check_and_pay"), {"confirm_toc": "on"}
    )

    assert response.status_code == 302
    assert response["Location"] == reverse("paypal:payment_error")
    assert not PayPalPayment.objects.exists()


def test_an_unknown_payment_on_the_way_back_redirects_to_the_error_page(paypal_client):
    response = paypal_client.get(reverse("paypal:capture_payment") + "?token=unknown")

    assert response["Location"] == reverse("paypal:payment_error")


def test_a_failed_capture_redirects_to_the_error_page(paypal_client, mocker):
    PayPalPayment.objects.create(
        temp_order_id="t", payment_id="PAY-1", amount=37.88, currency="EUR"
    )
    paypal_answers(mocker, order_status=422)

    response = paypal_client.get(reverse("paypal:capture_payment") + "?token=PAY-1")

    assert response["Location"] == reverse("paypal:payment_error")


def test_the_error_page_says_that_the_payment_failed(paypal_client):
    response = paypal_client.get(reverse("paypal:payment_error"))

    assert "Die Zahlung hat nicht geklappt" in response.content.decode()
