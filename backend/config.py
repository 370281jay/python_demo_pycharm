"""Application configuration settings for the TinyFrame backend."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
	"""Container for environment-driven settings.

	The default values target a local MySQL instance. They can be overridden by
	exporting environment variables matching the attribute names (uppercase or
	lowercase) before starting the server.
	"""

	mysql_host: str = "127.0.0.1"
	mysql_port: int = 3306
	mysql_user: str = "root"
	mysql_password: str = "810975"
	mysql_db: str = "tf_demo"

	class Config:
		env_prefix = "TF_"
		case_sensitive = False

	@property
	def sqlalchemy_dsn(self) -> str:
		"""Construct the SQLAlchemy DSN for the configured MySQL instance."""

		return (
			f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
			f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}"
		)


settings = Settings()
