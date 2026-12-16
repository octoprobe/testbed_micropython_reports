FROM python:3.13.3-slim-bookworm

WORKDIR /server

# Install system dependencies
RUN apt-get update && \
    apt-get install -y gh curl pgp unzip tzdata procps redis-server && \
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | gpg --dearmor -o /usr/share/keyrings/githubcli-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null && \
    apt-get update && \
    apt-get install -y gh && \
    apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/*

# Copy project
COPY ./pyproject.toml /server/
COPY ./README.md /server/
COPY ./app /server/app

# Install Python dependencies
# 'docker_rebuild_start.sh' passes a new CACHE_BUST on every build:
# This forces 'pip install' to run again and pull the latest 'testbed_micropython@main'.
ARG CACHE_BUST=0
RUN echo "CACHE_BUST=${CACHE_BUST}" && pip install --no-cache-dir .

# Hack
RUN mkdir -p /var/www && \
    chmod a+rwx /var/www && \
    mkdir /octoprobe_downloads && \
    chmod a+rwx /octoprobe_downloads

ENV OCTOPROBE_DOWNLOADS=/octoprobe_downloads
ENV HOME=/octoprobe_downloads

# Expose the port the app runs in
EXPOSE 80

# Define the command to start the container
CMD ["/bin/bash", "/server/app/support/start_uvicorn.sh"]
