<div align="center">
    <img src="assets/logo/logo.svg" alt="Morphulus Logo">
</div>
<br>
<div align="center">

![Version](https://img.shields.io/badge/Version-v26.11-06B6D4?style=flat&labelColor=0D1117)&nbsp;&nbsp;&nbsp;
![Python](https://img.shields.io/badge/Python-3.12%2B-06B6D4?style=flat&logo=python&logoColor=06B6D4&labelColor=0D1117)&nbsp;&nbsp;&nbsp;
![License](https://img.shields.io/badge/License-GPL--3.0-06B6D4?style=flat&labelColor=0D1117)&nbsp;&nbsp;&nbsp;
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-06B6D4?style=flat&labelColor=0D1117)
</div>

## **Introduction**

Morvulus is a modular command-line application written in Python, designed to discover, customize, obfuscate, and compile Python scripts.

It provides a workflow for configuring payload templates through dynamic placeholders, detecting dependencies, obfuscating source files with PyArmor, and compiling standalone executables with PyInstaller.

#### Supported Operating Systems:

* `Debian 12+`
* `Windows 10+`

#### Requirements:

* `Python 3.12+`

#### Overview

[View Application Screenshots](assets/img/)

## **Core Functionalities**

### Payload Discovery

Morvulus automatically discovers payload files stored in the `payloads/` directory.

- **Payload Detection:** Identifies files with the `.payload` extension.
- **Description Extraction:** Extracts descriptive comments beginning with `#//` and displays them in the terminal.
- **Placeholder Extraction:** Detects unique placeholders defined in `${VARIABLE_NAME}` format.
- **Dependency Detection:** Analyzes Python import statements to identify required packages.

### Dynamic Payload Configuration

Morvulus allows users to customize payload templates by providing values for their predefined placeholders.

- **Variable Management:** Extracts unique placeholders and makes them available for configuration.
- **Value Assignment:** Supports user-provided values and predefined configuration values.
- **Payload Generation:** Replaces placeholders with their assigned values and generates a Python source file.
- **Output Management:** Saves generated files under the `dist/` directory.

### Source Code Obfuscation

Morvulus integrates PyArmor to obfuscate generated Python source files.

- **PyArmor Integration:** Executes the PyArmor command-line tool to process generated source files.
- **Obfuscation Output:** Stores obfuscated files separately from the original generated source.
- **Error Handling:** Stops the workflow and reports errors when obfuscation fails.

### Executable Compilation

Morvulus uses PyInstaller to compile obfuscated Python files into standalone executables.

- **PyInstaller Integration:** Builds executables using the detected dependencies.
- **Standalone Executables:** Packages the Python application and its required dependencies.
- **Build Output:** Stores compiled executables under the `dist/` directory.
- **Build Error Handling:** Reports compilation errors and prevents unsuccessful builds from being treated as completed.

## **Project Structure**

```text
Morvulus/
├── assets/
│   ├── img/
│   │   ├── 01_branding.png              # Application startup screen
│   │   ├── 02_main-menu.png             # Application main menu screen
│   │   ├── 03_main-help.png             # Application main help screen
│   │   ├── 04_preparation-menu.png      # Application preparation menu screen
│   │   ├── 05_preparation-help.png      # Application preparation help screen
│   │   ├── 06_generation-section.png    # Payload generation section
│   │   └── 07_build-result.png          # Payload build process output screen
│   └── logo/
│       ├── logo.ico                     # Application icon in ICO format
│       ├── logo.png                     # Application logo in PNG format
│       └── logo.svg                     # Application logo in SVG format
├── src/
│   ├── config/                          # Application configuration
│   │   ├── constants.py                 # Application-wide constants
│   │   ├── environments.py              # Environment and system configuration
│   │   └── styles.py                    # Console styles and formatting definitions
│   ├── core/                            # Core application logic
│   │   ├── builder.py                   # Payload processing
│   │   ├── explorer.py                  # Payload discovery and exploration
│   │   ├── parser.py                    # Payload parsing and metadata extraction
│   │   └── pipeline.py                  # Workflow coordination and execution
│   ├── exception/                       # Custom exception definitions
│   │   └── errors.py                    # Application-specific error classes
│   ├── logger/                          # Logging infrastructure
│   │   ├── console.py                   # Console output and interaction logging
│   │   └── file.py                      # File-based logging
│   ├── payloads/                        # Payload templates
│   │   ├── information/                 # Information gathering payloads
│   │   ├── monitoring/                  # Monitoring-related payloads
│   │   │   ├── k_logger-gmail.payload
│   │   │   ├── k_logger-http.payload
│   │   │   └── k_logger-outlook.payload
│   │   ├── persistence/                 # Persistence-related payloads
│   │   └── shell/                       # Shell-related payloads
│   │       ├── bind_shell-tcp.payload
│   │       └── reverse_shell-http.payload
│   ├── tui/                             # Terminal user interface
│   │   ├── controller.py                # User interaction and menu control
│   │   └── renderer.py                  # Terminal interface rendering
│   ├── util/                            # Shared utility modules
│   │   ├── decorators.py                # Reusable function decorators
│   │   ├── dependencies.py              # Dependency detection and management
│   │   ├── types.py                     # Shared type variables and aliases
│   │   └── validators.py                # Input and path validation utilities
│   └── Morvulus.py                     # Application entry point
├── tests/
│   ├── integration/
│   │   ├── test_build_workflow.py       # Payload build workflow tests
│   │   └── test_inspection_workflow.py  # Payload inspection workflow tests
│   ├── unit/
│   │   ├── config/
│   │   │   └── test_environments.py     # Environment configuration tests
│   │   ├── core/
│   │   │   ├── test_builder.py          # Tests for payload construction
│   │   │   ├── test_explorer.py         # Tests for payload discovery
│   │   │   └── test_parser.py           # Tests for payload metadata parsing
│   │   ├── exception/
│   │   │   └── test_errors.py           # Custom exception tests
│   │   ├── logger/
│   │   │   └── test_file.py             # File logging tests
│   │   ├── tui/
│   │   │   └── test_renderer.py         # Tests for terminal output rendering
│   │   └── util/
│   │       ├── test_decorators.py       # Decorator utility tests
│   │       ├── test_dependencies.py     # Dependency management tests
│   │       └── test_validators.py       # Input validation tests
│   └── conftest.py                      # Shared pytest fixtures and configuration
├── .editorconfig                        # Editor configuration
├── .flake8                              # Flake8 configuration
├── .gitattributes                       # Git attribute definitions
├── .gitignore                           # Git ignore rules
├── CONTRIBUTING.md                      # Contribution guidelines
├── LICENSE                              # Project license
├── Makefile                             # Development and maintenance commands
├── pytest.ini                           # Pytest configuration
├── README.md                            # Project documentation
├── requirements-dev.txt                 # Development dependencies
└── requirements.txt                     # Runtime dependencies
```

## **Installation & Setup**

### 1. Clone the Repository

```bash
git clone https://github.com/AtahanPoyraz/Morvulus.git
cd Morvulus
```

### 2. Install Dependencies

Install the required dependencies using either `make` or `pip`.

#### Using make:

```bash
make install
```

#### Using pip:

```bash
pip install -r requirements.txt
```

### 3. Run Morvulus

Run Morvulus using either `make` or `python`.

#### Using make:

```bash
make run
```

#### Using python:

```bash
python src/Morvulus.py
```

## **Contributing**

Contributions to Morvulus are welcome, including bug reports, feature suggestions, code improvements, and documentation updates.

Before contributing, please review the [Contributing Guidelines](CONTRIBUTING.md), which outline the development standards, testing requirements, commit conventions, and contribution process.

For bug reports, feature suggestions, and security concerns, refer to the relevant reporting guidelines.

## **Security & Legal Notice**

> [!WARNING]
> For your own privacy and security, **only download Morvulus from this official GitHub repository.** Never download or execute copies obtained from third-party websites, file-sharing platforms, or other unofficial sources.

> [!IMPORTANT]
> Morvulus is intended strictly for **educational and authorized research** purposes. Users are solely responsible for ensuring that their use of the tool complies with all applicable laws and regulations.

## **Authors**

- [@AtahanPoyraz](https://github.com/AtahanPoyraz)

## **License**

This project is licensed under the [GNU General Public License v3.0](LICENSE).
