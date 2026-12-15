FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends g++ make && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN make test && useradd --create-home --uid 10001 lab
USER lab
EXPOSE 8080
CMD ["python3","-m","simulator.server","--host","0.0.0.0","--port","8080"]
