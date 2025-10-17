# Gemini Voice Client for ROS 2

This package provides a ROS 2 client that allows you to control a robot using natural language voice commands in Vietnamese. It uses the Google Gemini API for understanding complex commands and a local rule-based parser for simple movements.

## Prerequisites

Before you begin, ensure you have the following installed:

*   ROS 2 (Humble Hawksbill recommended).
*   A configured ROS 2 workspace.
*   The `xterm` terminal emulator: 
    ```bash
    sudo apt-get update && sudo apt-get install -y xterm
    ```
*   A Google API Key for the Gemini API.

## Installation

1.  **Set Google API Key:**
    Export your Google API Key as an environment variable. It's recommended to add this to your `~/.bashrc` file.
    ```bash
    export GOOGLE_API_KEY='YOUR_API_KEY_HERE'
    ```

2.  **Build the Package:**
    Navigate to your ROS 2 workspace and build the `gemini_client` package:
    ```bash
    cd /path/to/your/MCP_ws
    colcon build --packages-select gemini_client
    ```

## Usage

1.  **Source the Workspace:**
    In every new terminal you open, source your workspace to make the ROS packages available:
    ```bash
    cd /path/to/your/MCP_ws
    source install/setup.bash
    ```

2.  **Start the ROS Bridge:**
    This client requires the `rosbridge_server` to be running. Launch it using the provided launch file:
    ```bash
    ros2 launch gemini_client ros_bright.launch.py
    ```

3.  **Start the Voice Client:**
    In a **new terminal** (after sourcing it), run the main voice client launch file:
    ```bash
    ros2 launch gemini_client voice_client.launch.py
    ```

4.  **Interact:**
    A new `xterm` window will pop up. This window is running the voice client script. Click on this window and follow the on-screen prompt (`Nhấn Enter để bắt đầu ghi âm...`) to give your voice commands.
