.PHONY: security
security:
	@grep -vE '^\s*(#|$$)|@\s*git\+|://' requirements.txt > /tmp/requirements-audit.txt
	python3 -m pip_audit --progress-spinner off -r /tmp/requirements-audit.txt
