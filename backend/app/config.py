import os
import urllib.parse
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Pharmacy Inventory and Sales Management System"
    API_V1_STR: str = "/api"
    DEBUG: bool = True
    
    # Database Settings
    DB_SERVER: str = os.getenv("DB_SERVER", "localhost")
    DB_NAME: str = os.getenv("DB_NAME", "PharmacyDB")
    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_TRUSTED_CONNECTION: str = os.getenv("DB_TRUSTED_CONNECTION", "yes")
    DB_TRUST_SERVER_CERTIFICATE: str = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "pharmacy-super-secret-jwt-key-batch25-group07-secure-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        if self.DB_USER and self.DB_PASSWORD:
            odbc_str = (
                f"DRIVER={{{self.DB_DRIVER}}};"
                f"SERVER={self.DB_SERVER};"
                f"DATABASE={self.DB_NAME};"
                f"UID={self.DB_USER};"
                f"PWD={self.DB_PASSWORD};"
                f"TrustServerCertificate={self.DB_TRUST_SERVER_CERTIFICATE};"
            )
        else:
            odbc_str = (
                f"DRIVER={{{self.DB_DRIVER}}};"
                f"SERVER={self.DB_SERVER};"
                f"DATABASE={self.DB_NAME};"
                f"Trusted_Connection={self.DB_TRUSTED_CONNECTION};"
                f"TrustServerCertificate={self.DB_TRUST_SERVER_CERTIFICATE};"
            )
        return f"mssql+pyodbc:///?odbc_connect={urllib.parse.quote_plus(odbc_str)}"

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()
