from setuptools import find_packages, setup


setup(
    name="every-model",
    version="0.1.0",
    description="Starter catalog for global automobile engineering data sources.",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    include_package_data=True,
)
