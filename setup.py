from setuptools import find_packages, setup

setup(
    name="reportbuilder",
    version="0.1.0",
    description="Assemble EvidenceVault findings and a LootLog timeline into one client-ready pentest report",
    author="Ashraful Islam Niloy",
    license="MIT",
    python_requires=">=3.10",
    packages=find_packages(exclude=("tests",)),
    entry_points={"console_scripts": ["reportbuilder=reportbuilder.cli:main"]},
)
