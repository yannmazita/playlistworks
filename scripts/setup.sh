#!/bin/bash

set -e

command_exists() {
  command -v "$1" >/dev/null 2>&1
}

# --- Check for uv ---
if ! command_exists uv; then
  echo "Error: uv is not installed. Please install it:"
  echo "https://docs.astral.sh/uv/getting-started/installation/"
  exit 1
fi

# --- Check for GStreamer ---
if ! command_exists gst-launch-1.0; then
  echo "Error: GStreamer is not installed. Please install it:"
  echo "Fedora: sudo dnf install gstreamer1-devel gstreamer1-plugins-base gstreamer1-plugins-good gstreamer1-plugins-bad-free gstreamer1-plugins-ugly python3-gobject"
  echo "Arch Linux: sudo pacman -S gstreamer gst-plugins-base gst-plugins-good gst-plugins-bad gst-plugins-ugly gst-libav python-gobject
"
  exit 1
fi

# --- Set up uv environment ---
echo "Setting up uv environment..."

# Install the locked dependencies into .venv, using a Python version allowed by pyproject.toml.
uv sync --locked

echo "Setup complete! Start the application with: uv run python -m src.main"
