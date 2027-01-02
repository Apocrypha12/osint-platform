"""Setup for piilocal-intel standalone CLI tool."""
from setuptools import setup, find_packages

setup(
    name='piilocal-intel',
    version='0.1.2',
    description='Standalone intelligence tool for OSINT investigation: phone, email, DEA, vehicle, address, family graph',
    author='OSINT Platform',
    url='https://github.com/Apocrypha12/osint-platform',
    packages=find_packages(),
    entry_points={
        'console_scripts': [
            'piilocal-intel=piilocal_intel.cli:main',
        ],
    },
    python_requires='>=3.6',
    install_requires=[],
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
)
