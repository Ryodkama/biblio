#!/bin/bash
NAME=${USERNAME:-latest}

docker build \
  -t "biblio-core:${NAME}" \
  -f ./build/Dockerfile .
