# Production-Ready-End-to-End-Agentic-RAG-Project

Something I learnt while building this project:
The file __init__.py is called a package initializer file. It tells Python that a directory should be treated as a Python package (although modern Python also supports namespace packages without it).
Why are they useful?
They help organize your application into separate Python packages and support imports.
__init__.py does not automatically execute every Python file inside its folder.

It can contain initialization code or expose selected functions and classes, but for now, empty files are perfectly fine.