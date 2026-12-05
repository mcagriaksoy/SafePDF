import re
from setuptools import setup, find_packages

BASE_REQUIREMENTS = [
    "PyPDF2>=3.0.0",
    "PyMuPDF>=1.24.0,<2.0.0",
    "Pillow>=9.0.0",
    "pypdfium2>=4.0.0",
    "python-docx>=0.8.11",
    "pytesseract>=0.3.10",
    "PyGitHub>=1.55.0",
    "python-gnupg>=0.4.8",
    "tkinterdnd2>=0.3.0",
    "cryptography>=41.0.0",
    'winrt-Windows.Media.Ocr>=3.0.0; sys_platform == "win32"',
    'winrt-Windows.Graphics.Imaging>=3.0.0; sys_platform == "win32"',
    'winrt-Windows.Storage.Streams>=3.0.0; sys_platform == "win32"',
    'winrt-Windows.Globalization>=3.0.0; sys_platform == "win32"',
]

EXTRAS_REQUIRE = {
    "ocr": ["pytesseract>=0.3.10"],
}
EXTRAS_REQUIRE["full"] = sorted({dep for deps in EXTRAS_REQUIRE.values() for dep in deps})

# Read version from SafePDF/__init__.py
with open("SafePDF/__init__.py", "r", encoding="utf-8") as f:
    content = f.read()
    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
    version = match.group(1) if match else "0.0.1"

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="SafePDF",
    version=version,
    author="Mehmet Cagri Aksoy",
    author_email="info@safepdf.de",
    description="A safe PDF manipulation tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/mcagriaksoy/safepdf",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "SafePDF": ["text/**/*", "version.txt"],
    },
    install_requires=BASE_REQUIREMENTS,
    extras_require=EXTRAS_REQUIRE,
    entry_points={
        "console_scripts": [
            "safepdf=SafePDF.safe_pdf_app:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.14",
    ],
    python_requires=">=3.8",
)
