import asyncio
import json
import os
import sys
import re
import argparse
from typing import Any, Dict, List

# Imports for voice recognition
import sounddevice as sd
import numpy as np
import io
from scipy.io.wavfile import write
import speech_recognition as sr

import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool

from fastmcp.client import Client
from fastmcp.client.transports import StdioTransport

# --- Argument Parser Setup ---
parser = argparse.ArgumentParser(description="Gemini ROS Voice Client")
parser.add_argument("--mcp-server-path", type=str, default="/home/dwduong74/ros-mcp-server/server.py", help="Path to the ros-mcp-server/server.py script.")
parser.add_argument("--model-name", type=str, default="models/gemini-2.5-pro", help="Name of the Gemini model to use.")
parser.add_argument("--lang", type=str, default="vi-VN", help="Language for speech recognition.")
parser.add_argument("--cmd-vel-topic", type=str, default="/cmd_vel", help="ROS topic for velocity commands.")
parser.add_argument("--linear-vel", type=float, default=0.1, help="Default linear velocity (m/s).")
parser.add_argument("--angular-vel", type=float, default=0.5, help="Default angular velocity (rad/s).")
parser.add_argument("--default-duration", type=float, default=1.5, help="Default duration for movements without a specified value.")
parser.add_argument("--sample-rate", type=int, default=44100, help="Audio sample rate.")
parser.add_argument("--channels", type=int, default=1, help="Audio channels.")
args, _ = parser.parse_known_args()

# --- Voice Recognition Helper Functions ---
def record_on_enter():
    """Starts recording when Enter is pressed once, and stops when Enter is pressed again."""
    frames = []
    recording = False

    def callback(indata, frames_count, time_info, status):
        if recording:
            frames.append(indata.copy())

    input(">>> Nhấn Enter để bắt đầu ghi âm...")
    recording = True
    print("Đang ghi âm... Nhấn Enter lần nữa để dừng.", file=sys.stderr)

    with sd.InputStream(samplerate=args.sample_rate, channels=args.channels, dtype='int16', callback=callback):
        input()
        recording = False
    
    print("Ghi âm kết thúc.", file=sys.stderr)

    if not frames:
        return None

    audio_data = np.concatenate(frames, axis=0)
    buf = io.BytesIO()
    write(buf, args.sample_rate, audio_data)
    buf.seek(0)
    return buf

def recognize_speech(buf):
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(buf) as source:
            audio = recognizer.record(source)
        text = recognizer.recognize_google(audio, language=args.lang)
        return text.lower().strip()
    except sr.UnknownValueError:
        return None
    except Exception as e:
        print(f"Speech recognition error: {e}", file=sys.stderr)
        return None

# --- Rule-Based Parser ---
COMMANDS = {
    "tiến lên": "FORWARD", "đi thẳng": "FORWARD", "đi lên": "FORWARD",
    "tiến": "FORWARD", "forward": "FORWARD", "go": "FORWARD", "ahead": "FORWARD", "move forward": "FORWARD",
    "lùi lại": "BACKWARD", "lùi xuống": "BACKWARD", "lùi về": "BACKWARD",
    "lùi": "BACKWARD", "back": "BACKWARD", "reverse": "BACKWARD",
    "sang trái": "LEFT", "turn left": "LEFT", "trái": "LEFT", "left": "LEFT",
    "sang phải": "RIGHT", "turn right": "RIGHT", "phải": "RIGHT", "right": "RIGHT",
    "quay trái": "ROTATE_LEFT", "xoay trái": "ROTATE_LEFT", "rotate left": "ROTATE_LEFT",
    "quay phải": "ROTATE_RIGHT", "xoay phải": "ROTATE_RIGHT", "rotate right": "ROTATE_RIGHT",
    "dừng": "STOP", "dừng lại": "STOP", "ngừng": "STOP", "pause": "STOP", "đứng yên": "STOP", "stop": "STOP"
}
UNIT_CONVERT = {
    "cm": 0.01, "m": 1.0, "mét": 1.0, "độ": 1.0
}
    
def parse_command(text: str):
    direct = None
    for k, v in sorted(COMMANDS.items(), key=lambda x: -len(x[0])):
        if k in text:
            direct = v
            break
    value = None
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(m|mét|cm|độ)?", text)
    if match:
        value_str = match.group(1).replace(",", ".")
        value = float(value_str)
        unit = match.group(2)
        if not unit:
            if direct in ["FORWARD", "BACKWARD", "LEFT", "RIGHT"]: unit = "m"
            elif direct in ["ROTATE_LEFT", "ROTATE_RIGHT"]: unit = "độ"
        if unit and unit in UNIT_CONVERT:
            value *= UNIT_CONVERT[unit]
    return {"direct": direct, "value": value}

# --- Simple Command Executor ---
async def execute_simple_command(parsed_cmd, mcp_client):
    direct = parsed_cmd.get("direct")
    value = parsed_cmd.get("value")
    if not direct: return

    linear_vel, angular_vel, duration = args.linear_vel, args.angular_vel, args.default_duration
    msg = {}

    if direct == "STOP":
        await mcp_client.call_tool('publish_once', {'topic': args.cmd_vel_topic, 'msg_type': 'geometry_msgs/msg/Twist', 'msg': {'linear': {'x': 0, 'y': 0, 'z': 0}, 'angular': {'x': 0, 'y': 0, 'z': 0}}})
        print("Executed simple command: STOP", file=sys.stderr)
        return

    if value is not None:
        if direct in ["FORWARD", "BACKWARD"]:
            duration = abs(value / linear_vel)
            msg = {'linear': {'x': linear_vel if direct == "FORWARD" else -linear_vel}}
        elif direct in ["LEFT", "RIGHT"]:
            duration = abs(value / linear_vel)
            msg = {'linear': {'y': linear_vel if direct == "LEFT" else -linear_vel}}
        elif direct in ["ROTATE_LEFT", "ROTATE_RIGHT"]:
            rad_value = value * (3.14159 / 180.0)
            duration = abs(rad_value / angular_vel)
            msg = {'angular': {'z': angular_vel if direct == "ROTATE_LEFT" else -angular_vel}}
    else:
        actions = {"FORWARD": {'linear': {'x': linear_vel}}, "BACKWARD": {'linear': {'x': -linear_vel}}, "LEFT": {'linear': {'y': linear_vel}}, "RIGHT": {'linear': {'y': -linear_vel}}, "ROTATE_LEFT": {'angular': {'z': angular_vel}}, "ROTATE_RIGHT": {'angular': {'z': -angular_vel}}}
        msg = actions.get(direct, {})

    if not msg: return

    stop_msg = {'linear': {'x': 0, 'y': 0, 'z': 0}, 'angular': {'x': 0, 'y': 0, 'z': 0}}
    await mcp_client.call_tool('publish_for_durations', {'topic': args.cmd_vel_topic, 'msg_type': 'geometry_msgs/msg/Twist', 'messages': [msg, stop_msg], 'durations': [duration, 0.0]})
    print(f"Executed simple command: {direct} for {duration:.2f}s", file=sys.stderr)

# --- Original Helper Functions ---
def deep_convert(obj):
    if hasattr(obj, 'items'): return {key: deep_convert(value) for key, value in obj.items()}
    if isinstance(obj, (list, tuple)) or 'RepeatedComposite' in type(obj).__name__: return [deep_convert(item) for item in obj]
    return obj

def simplify_schema(schema):
    if not isinstance(schema, dict):
        if isinstance(schema, list):
            return [simplify_schema(item) for item in schema]
        return schema
    new_schema = schema.copy()
    for key in ['default', 'additionalProperties']:
        if key in new_schema:
            del new_schema[key]
    if 'anyOf' in new_schema:
        any_of_options = new_schema.pop('anyOf')
        for option in any_of_options:
            if option.get('type') != 'null':
                new_schema.update(option)
                break
    for key, value in new_schema.items():
        new_schema[key] = simplify_schema(value)
    return new_schema

def mcp_tools_to_gemini_tools(mcp_tools: List[Any]) -> List[Tool]:
    gemini_tools = []
    for tool in mcp_tools:
        if hasattr(tool, 'name') and hasattr(tool, 'description') and hasattr(tool, 'inputSchema'):
            simplified_schema = simplify_schema(tool.inputSchema)
            function_declaration = FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters=simplified_schema,
            )
            gemini_tools.append(Tool(function_declarations=[function_declaration]))
    return gemini_tools

# --- Main Application Loop ---
async def async_main():
    print("Đang cấu hình Gemini API...", file=sys.stderr)
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key: sys.exit("Lỗi: Biến môi trường GOOGLE_API_KEY chưa được thiết lập.")
    genai.api_key = api_key

    print("Đang kết nối đến ROS server...", file=sys.stderr)
    transport = StdioTransport(command=sys.executable, args=[args.mcp_server_path])
    mcp_client = Client(transport)

    try:
        async with mcp_client:
            print("Kết nối thành công. Đang khám phá công cụ...", file=sys.stderr)
            ros_tools_list = await mcp_client.list_tools()
            gemini_tools = mcp_tools_to_gemini_tools(ros_tools_list)
            print(f"Đã khám phá và chuyển đổi {len(gemini_tools)} công cụ ROS cho Gemini.", file=sys.stderr)

            if not gemini_tools: sys.exit("Không tìm thấy công cụ ROS nào.")

            robot_context = "No specific robot context provided."
            try:
                print("Đang lấy thông tin robot...", file=sys.stderr)
                specs_result = await mcp_client.call_tool('list_verified_robot_specifications', {})
                serializable_specs = deep_convert(specs_result.data)
                if serializable_specs and serializable_specs.get('specifications'):
                    robot_name = serializable_specs['specifications'][0]['name']
                    print(f"Đã tìm thấy robot: {robot_name}. Đang lấy cấu hình...", file=sys.stderr)
                    config_result = await mcp_client.call_tool('get_robot_config', {'name': robot_name})
                    robot_context = f"You are controlling '{robot_name}'. Config:\n{json.dumps(deep_convert(config_result.data), indent=2)}"
                    print("Đã nạp thành công ngữ cảnh cho robot.", file=sys.stderr)
            except Exception as e:
                print(f"Lỗi khi lấy thông tin robot: {e}", file=sys.stderr)

            prompt_lines = []
            prompt_lines.append(robot_context)
            prompt_lines.append("\nYou are an autonomous ROS robot controller...") # Truncated for brevity
            system_instruction = "".join(prompt_lines)
            
            model = genai.GenerativeModel(model_name=args.model_name, tools=gemini_tools, system_instruction=system_instruction)
            chat = model.start_chat()

            print("\n--- Bắt đầu phiên trò chuyện bằng giọng nói ---", file=sys.stderr)
            print("Sử dụng Ctrl+C để thoát.", file=sys.stderr)

            current_command_task = None

            async def handle_command(text_input):
                try:
                    is_complex = any(keyword in text_input for keyword in ["sau đó", "và", "tiếp theo", "rồi", "then", "and"])
                    parsed_cmd = parse_command(text_input)
                    if not is_complex and parsed_cmd.get("direct"):
                        print(">>>Đang thực thi lệnh điều khiển.", file=sys.stderr)
                        await execute_simple_command(parsed_cmd, mcp_client)
                    else:
                        print(">>>Đang thực thi lệnh điều khiển *** .", file=sys.stderr)
                        response = await asyncio.to_thread(chat.send_message, text_input)
                        response_part = response.candidates[0].content.parts[0]
                        if response_part.function_call.name:
                            tool_name = response_part.function_call.name
                            tool_args = deep_convert(response_part.function_call.args)
                            #print(f"\n>>> Gemini yêu cầu: {tool_name}({json.dumps(tool_args)})", file=sys.stderr)
                            await mcp_client.call_tool(tool_name, tool_args)
                        elif response_part.text:
                            print(f"\n>>> Phản hồi:\n{response_part.text}")
                except asyncio.CancelledError:
                    print("--- Tác vụ lệnh đã bị hủy ---", file=sys.stderr)
                except Exception as e:
                    print(f"Lỗi khi xử lý lệnh: {e}", file=sys.stderr)

            while True:
                print("\n--------------------", file=sys.stderr)
                audio_buffer = await asyncio.to_thread(record_on_enter)
                if not audio_buffer: continue

                print("...Đang nhận dạng giọng nói...", file=sys.stderr)
                user_input = await asyncio.to_thread(recognize_speech, audio_buffer)
                if not user_input: 
                    print("Không nhận dạng được giọng nói.", file=sys.stderr)
                    continue
                print(f"Bạn : {user_input}", file=sys.stderr)

                stop_keywords = ["dừng", "stop", "ngừng", "pause", "đứng yên"]
                if user_input.strip() in stop_keywords:
                    print(">>> Lệnh dừng khẩn cấp!", file=sys.stderr)
                    if current_command_task and not current_command_task.done():
                        print("...Đang hủy bỏ lệnh hiện tại...", file=sys.stderr)
                        current_command_task.cancel()
                    
                    print("...Gửi lệnh STOP tức thời đến robot...", file=sys.stderr)
                    stop_task = asyncio.create_task(mcp_client.call_tool('publish_once', {'topic': args.cmd_vel_topic, 'msg_type': 'geometry_msgs/msg/Twist', 'msg': {'linear': {'x': 0, 'y': 0, 'z': 0}, 'angular': {'x': 0, 'y': 0, 'z': 0}}}))
                    await stop_task
                    current_command_task = None
                    continue

                if current_command_task and not current_command_task.done():
                    print(">>> Lệnh mới được nhận, hủy bỏ lệnh cũ...", file=sys.stderr)
                    current_command_task.cancel()

                current_command_task = asyncio.create_task(handle_command(user_input))

    except Exception as e:
        print(f"\nĐã xảy ra lỗi: {e}", file=sys.stderr)
    finally:
        print("\nĐang thoát phiên tương tác.", file=sys.stderr)

def main():
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        print("\nĐã thoát.", file=sys.stderr)

if __name__ == "__main__":
    main()
