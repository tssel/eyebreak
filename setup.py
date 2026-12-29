from setuptools import setup

APP = ["eye_break.py"]
OPTIONS = {
    "arch": "universal2",
    "plist": {
        "CFBundleName": "Eye Break",
        "CFBundleDisplayName": "Eye Break",
        "CFBundleIdentifier": "com.thomassellars.eye-break",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1.0.0",
        "LSUIElement": True,
        "LSMinimumSystemVersion": "10.13",
        "NSHumanReadableCopyright": "MIT License",
    },
    "includes": ["AppKit", "Foundation", "objc"],
    "excludes": ["tkinter", "test", "unittest", "pydoc_data"],
}

setup(
    app=APP,
    name="Eye Break",
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
