"""
Setup script for COSM_RPG framework.
"""

from setuptools import setup, find_packages

setup(
    name="cosm-rpg",
    version="0.1.0",
    description="COSM: Cognitive Society Framework for Emergent Intelligence",
    author="COSM Development Team",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        # Will be populated as dependencies are identified
    ],
)

