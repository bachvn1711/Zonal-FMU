import time

import logging

from socket_can_client import create_default_client, CANClient  # Giả sử module của bạn tên là can_module.py
 
# Thiết lập logging để xem thông tin

logging.basicConfig(level=logging.INFO)
 
def test_can_send_receive():

    """

    Test gửi và nhận CAN message trên Windows

    """

    print("Khởi tạo CAN client trên Windows...")

    try:

        # Tạo CAN client mặc định cho Windows (sẽ dùng PCAN hoặc virtual)

        can_client = create_default_client(

            channel="PCAN_USBBUS1",  # Hoặc "PCAN_USBBUS1", "PCAN_PCIBUS1", v.v. tùy theo phần cứng

            bitrate=500000,

            can_fd=False

        )

        print(f"CAN client đã khởi tạo: {can_client._bus.channel_info}")

        # Chuẩn bị data để gửi (0x11223344 dưới dạng bytes)

        # 0x11223344 là 4 byte: 0x11, 0x22, 0x33, 0x44

        data_to_send = bytes([0x11, 0x22, 0x33, 0x44])

        # ID cần gửi

        arbitration_id = 0x31C

        print(f"\nĐang gửi CAN message...")

        print(f"  ID: 0x{arbitration_id:X} (hex)")

        print(f"  Data: {data_to_send.hex()} (hex)")

        print(f"  Data: {list(data_to_send)} (decimal)")

        # Gửi message

        can_client.send(

            arbitration_id=arbitration_id,

            data=data_to_send,

            is_extended_id=False,  # Standard ID (11-bit)

            is_fd=False  # CAN Classic, không phải CAN FD

        )

        print("✓ Message đã được gửi thành công!")

        # Thử nhận message (trong trường hợp loopback hoặc có thiết bị khác gửi)

        print("\nĐang chờ nhận CAN message (timeout: 2 giây)...")

        # Có thể thử gửi và nhận lại nếu sử dụng virtual interface với loopback

        received_msg = can_client.recv(timeout=2.0)

        if received_msg:

            print(f"✓ Đã nhận được message:")

            print(f"  ID: 0x{received_msg.get_arbitration_id():X}")

            print(f"  Data: {received_msg.get_data().hex()}")

            print(f"  Extended ID: {received_msg.is_extended_id()}")

            print(f"  Timestamp: {received_msg.get_timestamp()}")

        else:

            print("✗ Không nhận được message nào trong thời gian chờ")

            print("Lưu ý: Điều này có thể bình thường nếu không có thiết bị nào gửi message tới")

        # Gửi thêm một vài message để test

        print("\n--- Test gửi nhiều message ---")

        test_messages = [

            (0x100, bytes([0x01, 0x02, 0x03, 0x04])),

            (0x200, bytes([0xAA, 0xBB, 0xCC, 0xDD])),

            (0x31C, bytes([0x55, 0x66, 0x77, 0x88])),  # Cùng ID khác data

        ]

        for msg_id, msg_data in test_messages:

            print(f"Gửi ID: 0x{msg_id:X}, Data: {msg_data.hex()}")

            can_client.send(

                arbitration_id=msg_id,

                data=msg_data,

                is_extended_id=False

            )

            time.sleep(0.1)  # Chờ một chút giữa các message

        print("\n✓ Đã gửi xong tất cả test messages!")

    except Exception as e:

        print(f"✗ Lỗi: {e}")

        print("\nHướng dẫn khắc phục:")

        print("1. Nếu dùng PCAN: Đảm bảo cáp PCAN-USB đã kết nối và driver đã cài đặt")

        print("2. Thử channel khác: 'PCAN_USBBUS1', 'PCAN_USBBUS2', v.v.")

        print("3. Nếu không có PCAN, hệ thống sẽ dùng virtual interface")

        print("4. Kiểm tra xem PCAN-View có thể gửi/nhận message không (nếu có cài)")

    finally:

        # Dọn dẹp

        if 'can_client' in locals():

            print("\nĐang dừng CAN client...")

            can_client.stop()

            print("✓ CAN client đã dừng")
 
def test_virtual_interface():

    """

    Test với virtual interface (không cần phần cứng thật)

    """

    print("\n\n--- Test với Virtual Interface ---")

    try:

        # Tạo virtual interface (luôn hoạt động, không cần phần cứng)

        can_client = CANClient(

            interface="virtual",

            channel="virtual_channel",

            bitrate=500000,

            fd=False

        )

        print(f"Virtual CAN client đã khởi tạo: {can_client._bus.channel_info}")

        # Gửi message test

        data_to_send = bytes([0x11, 0x22, 0x33, 0x44])

        arbitration_id = 0x31C

        print(f"\nGửi message qua virtual interface:")

        print(f"  ID: 0x{arbitration_id:X}")

        print(f"  Data: {data_to_send.hex()}")

        can_client.send(

            arbitration_id=arbitration_id,

            data=data_to_send,

            is_extended_id=False

        )

        print("✓ Message đã được gửi qua virtual interface!")

        # Với virtual interface, chúng ta có thể nhận lại message

        # nếu có thiết bị ảo khác gửi, hoặc nếu chúng ta thiết lập loopback

        print("\nThử nhận message từ virtual interface...")

        # Gửi một message khác và thử nhận

        can_client.send(

            arbitration_id=0x123,

            data=bytes([0x99, 0x88, 0x77]),

            is_extended_id=False

        )

        # Cần một client khác hoặc thread khác để gửi/nhận trong virtual interface

        print("Lưu ý: Virtual interface cần có nơi gửi và nơi nhận riêng để test đầy đủ")

    except Exception as e:

        print(f"✗ Lỗi với virtual interface: {e}")

    finally:

        if 'can_client' in locals():

            can_client.stop()
 
def main():

    """

    Hàm chính để test CAN module

    """

    print("=== Test CAN Module trên Windows ===")

    print("Mục tiêu: Gửi CAN message với ID=0x31C, Data=0x11223344")

    # Test 1: Với CAN client mặc định (tự động chọn interface)

    test_can_send_receive()

    # Test 2: Với virtual interface (không cần phần cứng)

    test_virtual_interface()

    print("\n=== Kết thúc test ===")

    input("Nhấn Enter để thoát...")
 
if __name__ == "__main__":

    main()
 