# Gemini Voice Client cho ROS 2

Gói này cung cấp một client ROS 2 cho phép bạn điều khiển robot bằng các lệnh giọng nói ngôn ngữ tự nhiên bằng tiếng Việt. Nó sử dụng Google Gemini API để hiểu các lệnh phức tạp và một bộ phân tích dựa trên quy tắc cục bộ cho các chuyển động đơn giản.

## Yêu cầu cần có

Trước khi bắt đầu, hãy đảm bảo bạn đã cài đặt những thứ sau:

*   ROS 2 (khuyến nghị bản Humble Hawksbill).
*   Một không gian làm việc ROS 2 đã được cấu hình.
*   Trình giả lập terminal `xterm`:
    ```bash
    sudo apt-get update && sudo apt-get install -y xterm
    ```
*   Một khóa API của Google cho Gemini API.

## Cài đặt

1.  **Thiết lập Google API Key:**
    Xuất khóa API Google của bạn thành một biến môi trường. Khuyến nghị thêm dòng này vào tệp `~/.bashrc` của bạn.
    ```bash
    export GOOGLE_API_KEY='YOUR_API_KEY_HERE'
    ```

2.  **Biên dịch gói:**
    Đi tới không gian làm việc ROS 2 của bạn và biên dịch gói `gemini_client`:
    ```bash
    cd /path/to/your/MCP_ws
    colcon build --packages-select gemini_client
    ```

## Sử dụng

1.  **Source không gian làm việc:**
    Trong mỗi terminal mới bạn mở, hãy source không gian làm việc để các gói ROS có thể được sử dụng:
    ```bash
    cd /path/to/your/MCP_ws
    source install/setup.bash
    ```

2.  **Khởi chạy ROS Bridge:**
    Client này yêu cầu `rosbridge_server` phải đang chạy. Khởi chạy nó bằng tệp launch được cung cấp:
    ```bash
    ros2 launch gemini_client ros_bright.launch.py
    ```

3.  **Khởi chạy Voice Client:**
    Trong một **terminal mới** (sau khi đã source), chạy tệp launch chính của voice client:
    ```bash
    ros2 launch gemini_client voice_client.launch.py
    ```

4.  **Tương tác:**
    Một cửa sổ `xterm` mới sẽ bật lên. Cửa sổ này đang chạy script voice client. Nhấp vào cửa sổ này và làm theo lời nhắc trên màn hình (`Nhấn Enter để bắt đầu ghi âm...`) để ra lệnh bằng giọng nói.