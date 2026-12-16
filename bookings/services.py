"""Service layer：業務規則住在這裡（廚師）。

不認識 HTTP：成功就 return 結果，失敗就 raise 例外，
由呼叫的人決定怎麼處理（API 轉成 400、排程寫 log……）。
"""

from .models import Booking

# 只有這兩種狀態可以取消；已完成、已取消都不行（狀態轉換規則，spec 故事 3）
CANCELLABLE_STATUSES = {Booking.Status.PENDING, Booking.Status.CONFIRMED}


class BookingNotCancellable(Exception):
    """這筆預約目前的狀態不能取消。"""


def cancel_booking(booking: Booking) -> Booking:
    """取消預約（軟刪除）：狀態改成已取消，資料保留。"""
    if booking.status not in CANCELLABLE_STATUSES:
        raise BookingNotCancellable(f"{booking.get_status_display()}的預約不能取消。")
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status", "updated_at"])
    return booking
