from setuptools import setup, find_packages

setup(
    name="creatorshield",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "click>=8.1",
        "rich>=13.0",
        "pillow>=10.0",
        "imagehash>=4.3",
        "cryptography>=42.0",
        "requests>=2.32",
        "reportlab>=4.0",
        "qrcode>=7.4",
        "python-dateutil>=2.9",
    ],
    entry_points={
        "console_scripts": [
            "creatorshield=creatorshield.cli:cli",
        ],
    },
    python_requires=">=3.11",
)
