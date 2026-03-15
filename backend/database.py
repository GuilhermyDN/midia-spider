from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import enum

DATABASE_URL = "sqlite:///./midia_spider.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class PostStatus(str, enum.Enum):
    draft = "draft"
    approved = "approved"
    rejected = "rejected"
    published = "published"


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    caption = Column(Text, nullable=False)
    hashtags = Column(Text, nullable=False)
    source_url = Column(String(500), nullable=True)
    source_title = Column(String(300), nullable=True)
    image_path = Column(String(500), nullable=True)
    status = Column(String(20), default="draft")
    batch_id = Column(String(50), nullable=True)   # groups 2 posts gerados juntos
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = Column(DateTime, nullable=True)


class PublishJob(Base):
    """Fila de publicação — uma entrada por plataforma por post aprovado."""
    __tablename__ = "publish_jobs"

    id          = Column(Integer, primary_key=True, index=True)
    post_id     = Column(Integer, nullable=False, index=True)
    platform    = Column(String(20), nullable=False)   # instagram | facebook | linkedin
    status      = Column(String(20), default="queued") # queued | publishing | published | failed | pending_config
    post_url    = Column(String(500), nullable=True)   # URL do post publicado
    error_msg   = Column(Text, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)
    published_at= Column(DateTime, nullable=True)


class OAuthToken(Base):
    """Tokens OAuth das plataformas sociais — um registro por plataforma conectada."""
    __tablename__ = "oauth_tokens"

    id            = Column(Integer, primary_key=True, index=True)
    platform      = Column(String(20), unique=True, nullable=False)  # meta | linkedin
    access_token  = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at    = Column(DateTime, nullable=True)
    account_name  = Column(String(200), nullable=True)   # nome da Page / Org
    account_id    = Column(String(100), nullable=True)   # page_id / org_id
    extra         = Column(Text, nullable=True)           # JSON com dados extras
    connected_at  = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
