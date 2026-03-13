.PHONY: help build install clean pkg-deb

help:
	@echo "VPP SNMP Agent - Makefile"
	@echo ""
	@echo "Available targets:"
	@echo "  build      - Build the Python package"
	@echo "  install    - Install the package locally"
	@echo "  clean      - Clean build artifacts"
	@echo "  pkg-deb    - Create Debian package"
	@echo "  help       - Show this help message"

build:
	python3 setup.py build

install:
	python3 setup.py install

clean:
	rm -rf build/ dist/ *.egg-info
	rm -rf debian/vpp-snmp-agent debian/.debhelper debian/files
	rm -rf debian/*.log debian/*.substvars
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

pkg-deb:
	@echo "Building Debian package..."
	dpkg-buildpackage -us -uc -b
	@echo "Package built successfully"
	@ls -lh ../vpp-snmp-agent_*.deb
