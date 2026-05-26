from setuptools import setup, find_packages

setup(
    name="sports-data-pipeline",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="End-to-end sports data pipeline with ML recommendations",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pandas>=2.0.0",
        "numpy>=1.24.0",
        "scikit-learn>=1.3.0",
        "streamlit>=1.29.0",
        "boto3>=1.34.0",
        "snowflake-connector-python>=3.5.0",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "sports-pipeline=src.cli:main",
        ],
    },
)