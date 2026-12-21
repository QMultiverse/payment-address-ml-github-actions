# The command-line program, with a model trained while the image is built.
#
#   docker build -t address-country:local .
#   docker run --rm -v "$PWD/files:/data" address-country:local --input /data/in.csv --output /data/out.csv

# ---- stage 1: install the package and train the model ----
FROM python:3.13-slim AS build
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data
RUN pip install --no-cache-dir --prefix=/install . \
 && PYTHONPATH=/install/lib/python3.13/site-packages /install/bin/address-country-train \
        --output /build/models/model.joblib --countries data/countries_snapshot.json

# ---- stage 2: only what is needed to run ----
FROM python:3.13-slim
COPY --from=build /install /usr/local
COPY --from=build /build/models /app/models
ENV ADDRESS_COUNTRY_MODEL=/app/models/model.joblib \
    ADDRESS_COUNTRY_CACHE=/tmp/address_country/countries.json \
    PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 app
USER app
WORKDIR /data
ENTRYPOINT ["address-country"]
