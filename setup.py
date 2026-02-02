from setuptools import setup, find_packages

setup(
    name="slop-the-slop",
    version="0.1.0",
    description="Detect AI-generated code in GitHub repositories with harsh, uncompromising standards",
    long_description=open('README.md').read(),
    long_description_content_type='text/markdown',
    author="Slop-the-slop",
    author_email="",
    url="",
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    install_requires=[
        'requests>=2.31.0',
        'GitPython>=3.1.40',
        'python-dotenv>=1.0.0',
        'tqdm>=4.66.1',
        'click>=8.1.7'
    ],
    entry_points={
        'console_scripts': [
            'slop-the-slop=slop_the_slop.slop_the_slop:cli',
        ],
    },
    python_requires='>=3.8',
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Software Development :: Quality Assurance',
        'Topic :: Utilities'
    ],
    keywords='ai detection, code analysis, github, llm, quality assurance'
)