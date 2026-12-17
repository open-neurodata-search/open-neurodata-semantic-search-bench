# The card builder's image: Python, pybids and the spreadsheet readers, and git for the
# GitHub mirror of OpenNeuro (FETCH_GIT). Built before the sandboxed run;
# the run itself has no network except the logging proxy.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
WORKDIR /work
