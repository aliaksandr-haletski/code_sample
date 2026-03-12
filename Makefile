.EXPORT_ALL_VARIABLES:

DOTENV_BASE_FILE ?= .env
-include $(DOTENV_BASE_FILE)

POETRY_VERSION = 1.8.3
POETRY ?= $(HOME)/.poetry/bin/poetry

COMPOSE_FILE ?= docker/docker-compose.yml
SOURCE_FILES ?= server
LAMBDA_BASE_ROUTE ?= server/core/aws/lambda

AWS_LAMBDA_NAME ?= lambda-handler-example
AWS_LAMBDA_REPOSITORY ?= $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION_NAME).amazonaws.com/$(AWS_LAMBDA_NAME):latest

MIGRATIONS_DB_CONFIG = server/alembic.ini

.PHONY: install-poetry
install-poetry:
	curl -sSL https://install.python-poetry.org | python3 -

.PHONY: install-packages
install-packages:
	poetry install

.PHONY: install
install: install-poetry install-packages

.PHONY: docker-build
docker-build:
	@docker build \
		--tag=backend \
		--file=docker/Dockerfile \
		--build-arg BUILD_RELEASE=dev \
		.

.PHONY: docker-up
docker-up:
	docker-compose -f $(COMPOSE_FILE) --env-file=.env up --remove-orphans -d
	docker-compose ps

.PHONY: docker-down
docker-down:
	docker-compose -f $(COMPOSE_FILE) down

.PHONY: docker-prune
docker-prune:
	docker container prune -f
	docker volume prune -f

.PHONY: docker-logs
docker-logs:
	docker-compose -f $(COMPOSE_FILE) logs --follow

.PHONY: docker-bash
docker-bash:
	docker-compose -f $(COMPOSE_FILE) exec backend bash

.PHONY: lint-flake8
lint-flake8:
	poetry run flake8 ./$(SOURCE_FILES)

.PHONY: isort
isort:
	poetry run isort ./${SOURCE_FILES}

.PHONY: black
black:
	poetry run black ./${SOURCE_FILES}

.PHONY: test-local
test-local:
	POSTGRES_SERVER=localhost poetry run pytest tests/.

.PHONY: version-dev
version-dev:
	poetry version 1.0.0-dev.$(CI_PIPELINE_ID)

.PHONY: version-release
version-release:
	poetry version 1.$(CI_PIPELINE_ID).0

.PHONY: service
service:
	poetry run python -m server.main

.PHONY: migrate-local
migrate-local:
	POSTGRES_SERVER=localhost poetry run alembic --config $(MIGRATIONS_DB_CONFIG) upgrade head

.PHONY: migrate
migrate:
	docker-compose -f $(COMPOSE_FILE) exec backend poetry run alembic --config $(MIGRATIONS_DB_CONFIG) upgrade head

.PHONY: migrations
migrations:
	docker-compose -f $(COMPOSE_FILE) exec backend poetry run alembic --config $(MIGRATIONS_DB_CONFIG) revision --autogenerate --message auto
	@echo "Fixing file permissions..."
	@sudo chown -R $(shell id -u):$(shell id -g) server/alembic/versions/
	@chmod 644 server/alembic/versions/*.py

.PHONY: migrations-local
migrations-local:
	POSTGRES_SERVER=localhost poetry run alembic --config $(MIGRATIONS_DB_CONFIG) revision --autogenerate --message auto

.PHONY: alembic-history
alembic-history:
	docker-compose exec backend poetry run alembic --config $(MIGRATIONS_DB_CONFIG) history

.PHONY: alembic-downgrade
alembic-downgrade:
	docker-compose exec backend poetry run alembic --config $(MIGRATIONS_DB_CONFIG) downgrade -1

.PHONY: alembic-downgrade-local
alembic-downgrade-local:
	POSTGRES_SERVER=localhost poetry run alembic --config $(MIGRATIONS_DB_CONFIG) downgrade -1

.PHONY: alembic-merge-heads
alembic-merge-heads:
	docker-compose -f $(COMPOSE_FILE) exec backend poetry run alembic --config $(MIGRATIONS_DB_CONFIG) merge heads

.PHONY: alembic-merge-heads-local
alembic-merge-heads-local:
	POSTGRES_SERVER=localhost poetry run alembic --config $(MIGRATIONS_DB_CONFIG) merge heads

.PHONY: deploy-lambda
deploy-lambda:
	@docker build --platform=linux/amd64 --provenance=false --tag=$(AWS_LAMBDA_NAME) --file=docker/Dockerfile-$(AWS_LAMBDA_NAME) --build-arg BUILD_RELEASE=dev .

	# Create repository if not exists
	aws ecr describe-repositories --repository-names $(AWS_LAMBDA_NAME) || aws ecr create-repository --repository-name $(AWS_LAMBDA_NAME)
 	# Authorize to AWS ECR
	aws ecr get-login-password --region $(AWS_REGION_NAME) | docker login --username AWS --password-stdin $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION_NAME).amazonaws.com

	# Tag image
	docker tag $(AWS_LAMBDA_NAME):latest $(AWS_LAMBDA_REPOSITORY)
	# Push image
	docker push $(AWS_LAMBDA_REPOSITORY)

	aws lambda create-function \
	--function-name $(AWS_LAMBDA_NAME) \
	--package-type Image \
	--code ImageUri=$(AWS_LAMBDA_REPOSITORY) \
	--role $(AWS_LAMBDA_ROLE_ARN) \
	--region $(AWS_REGION_NAME) || \
	aws lambda update-function-code \
		--function-name $(AWS_LAMBDA_NAME) \
		--image-uri $(AWS_LAMBDA_REPOSITORY) \
		--region $(AWS_REGION_NAME)
