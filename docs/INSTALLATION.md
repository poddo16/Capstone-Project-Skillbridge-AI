# SkillBridge AI Installation Guide

This guide explains how to set up a local development environment, install dependencies, verify syntax compilation, and run tests for SkillBridge AI.

## Prerequisites

* Python 3.10 or newer (Python 3.11 is used in the GitHub Actions workflow)
* `pip` and `venv` module support
* Git for version control and pushing changes to GitHub

## Step by Step Setup

1. Clone the repository and open the project root directory in your terminal.
2. Create a virtual environment with `python -m venv .venv`.
3. Activate the virtual environment (`source .venv/bin/activate` on Linux or macOS, or `.venv\Scripts\activate` on Windows PowerShell).
4. Upgrade `pip` with `python -m pip install --upgrade pip`.
5. Install application and test dependencies with `pip install -r requirements.txt pytest pytest-cov`.

## Environment Variables

* `SECRET_KEY` sets the Flask session and security key (defaults to a development key if unset).
* `DATABASE_URL` sets the SQLAlchemy database connection string (defaults to `sqlite:///skillbridge.db` if unset).

## Verification Commands

1. Check syntax compilation across the application package with `python -m compileall app`.
2. Run unit and integration tests with coverage output using `pytest -v --cov=app --cov-report=term-missing`.
