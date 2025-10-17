import sys
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.substitutions import LaunchConfiguration, FindExecutable

def generate_launch_description():
    # Find the python executable used by the current environment
    python_executable = sys.executable

    # Absolute path to the client script
    client_script_path = '/home/dwduong74/MCP_ws/src/gemini_client/gemini_client/client.py'

    # Declare launch arguments that can be passed from the command line
    mcp_server_path_arg = DeclareLaunchArgument(
        'mcp_server_path',
        default_value='/home/dwduong74/ros-mcp-server/server.py',
        description='Path to the ros-mcp-server/server.py script.'
    )
    model_name_arg = DeclareLaunchArgument(
        'model_name',
        default_value='models/gemini-2.5-pro',
        description='Name of the Gemini model to use.'
    )
    linear_vel_arg = DeclareLaunchArgument(
        'linear_vel',
        default_value='0.2',
        description='Default linear velocity (m/s).'
    )

    # The ExecuteProcess action which opens a new xterm window
    # and runs the python script inside it.
    execute_process_action = ExecuteProcess(
        cmd=[
            FindExecutable(name='xterm'),
            '-e',
            python_executable,
            client_script_path,
            '--model-name', LaunchConfiguration('model_name'),
            '--linear-vel', LaunchConfiguration('linear_vel'),
            '--mcp-server-path', LaunchConfiguration('mcp_server_path')
        ],
        output='screen'
    )

    return LaunchDescription([
        mcp_server_path_arg,
        model_name_arg,
        linear_vel_arg,
        execute_process_action
    ])
