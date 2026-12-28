# Runs the project's scripts, tests and checks the same way on any computer.
#
#   docker build -t usgs-waterservice .
#   docker run --rm usgs-waterservice                              # the offline tests
#   docker run --rm usgs-waterservice python -m compare.compare    # the comparison
#   docker run --rm -e USGS_API_KEY usgs-waterservice python -m compare.check
#
# The base image is pinned to a digest, so each build starts from the same
# bytes. Dependabot proposes updates to the digest.
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install the pinned packages first, so that a change to the code does not
# repeat this step.
COPY requirements.txt .
RUN python -m pip install -r requirements.txt

# .dockerignore keeps secrets (.env), the git history and local environments out.
COPY . .

# Run as a user without administrator rights.
RUN useradd --create-home --uid 10001 runner && chown -R runner /app
USER runner

CMD ["python", "-m", "pytest"]
