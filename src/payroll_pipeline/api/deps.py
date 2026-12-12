"""What each request is given: a database connection of its own, and the loaded tax rules."""

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request

from payroll_pipeline.gateway.client import GatewayClient
from payroll_pipeline.rules import TaxRules
from payroll_pipeline.settings import Settings
from payroll_pipeline.storage.db import connect


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
	"""Open a connection for this request and close it after the response is sent."""
	connection = connect(request.app.state.settings.database_path)
	try:
		yield connection
	finally:
		connection.close()


def get_rules(request: Request) -> TaxRules:
	"""The tax rules, loaded once when the app started."""
	rules: TaxRules = request.app.state.rules
	return rules


def get_settings(request: Request) -> Settings:
	"""The settings the app was created with."""
	settings: Settings = request.app.state.settings
	return settings


def get_gateway(request: Request) -> Iterator[GatewayClient]:
	"""A gateway client for this request, closed afterwards (tests replace this dependency)."""
	settings: Settings = request.app.state.settings
	client = GatewayClient(
		settings.gateway_url,
		max_attempts=settings.gateway_max_attempts,
		timeout_seconds=settings.gateway_timeout_seconds,
	)
	try:
		yield client
	finally:
		client.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]
Rules = Annotated[TaxRules, Depends(get_rules)]
AppSettings = Annotated[Settings, Depends(get_settings)]
Gateway = Annotated[GatewayClient, Depends(get_gateway)]
