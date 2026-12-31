from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription 
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, EnvironmentVariable
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mesh_map', description='.ply'),
        DeclareLaunchArgument('serial_port', default_value='/dev/ttyUSB0'),
        DeclareLaunchArgument('lidar_z', default_value='0.3', description='LiDARの高さ[m]'),
        DeclareLaunchArgument('localization', 
                              default_value=PathJoinSubstitution([FindPackageShare('matsuo'), 'config', 'localization.yaml'])),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution(
                    [FindPackageShare('sllidar_ros2'), 'launch', 'sllidar_s1_launch.py'])
            ),
            launch_arguments={
                'serial_port': LaunchConfiguration('serial_port'),
                'frame_id': 'laser',
            }.items(),
        ),

        # 2. /scan -> /cloud
        Node(package='pointcloud_to_laserscan',
             executable='laserscan_to_pointcloud_node',
             remappings=[('scan_in', '/scan'), ('cloud', '/cloud')]),

        # 3. NDT (map -> odom)。base_link -> laser のTFもここで出る
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution(
                    [FindPackageShare('lidar_localization_ros2'), 'launch', 'lidar_localization.launch.py'])
            ),
            launch_arguments={
                'localization_param_dir': LaunchConfiguration('localization'),
                'cloud_topic': '/cloud',
                'lidar_frame_id': 'laser',
                'lidar_tf_z': LaunchConfiguration('lidar_z'),
            }.items(),
        ),

        # 4. mesh_navigation
        Node(package='mbf_mesh_nav',
             executable='mbf_mesh_nav',
             name='move_base_flex',
             output='screen',
             remappings=[('/move_base_flex/cmd_vel', '/cmd_vel')],
             parameters=[PathJoinSubstitution([FindPackageShare('matsuo'), 'config', 'mesh_nav.yaml']), {
                 'mesh_map.mesh_file': LaunchConfiguration('mesh_map'),
                 'mesh_map.mesh_working_file': PathJoinSubstitution([EnvironmentVariable('HOME'), 'map_work.h5'])
             }]),
    ])
