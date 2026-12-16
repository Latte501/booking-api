"""Service layer 的單元測試：不打 API，直接測業務規則（金字塔最底層）。"""

import pytest

from bookings.factories import BookingFactory
from bookings.models import Booking
from bookings.services import BookingNotCancellable, cancel_booking


@pytest.mark.django_db
@pytest.mark.parametrize("status", [Booking.Status.PENDING, Booking.Status.CONFIRMED])
def test_cancel_booking_sets_status_cancelled(status):
    booking = BookingFactory(status=status)

    cancel_booking(booking)

    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


@pytest.mark.django_db
@pytest.mark.parametrize("status", [Booking.Status.COMPLETED, Booking.Status.CANCELLED])
def test_cancel_booking_rejects_final_statuses(status):
    booking = BookingFactory(status=status)

    with pytest.raises(BookingNotCancellable):
        cancel_booking(booking)

    booking.refresh_from_db()
    assert booking.status == status  # 狀態沒被改到
