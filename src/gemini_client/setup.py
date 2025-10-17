import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'gemini_client'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
    ],
    install_requires=[
        'setuptools',
        'google-generativeai',
        'sounddevice',
        'numpy',
        'scipy',
        'SpeechRecognition',
        'fastmcp',
    ],
    zip_safe=True,
    maintainer='dwduong74',
    maintainer_email='duongnguyen7325@gmail.com',
    description='A ROS 2 client that uses Google Gemini for voice control of a robot.',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
            entry_points={
                'console_scripts': [
                ],
            },)