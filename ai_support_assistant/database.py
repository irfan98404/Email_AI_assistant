from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Database setup - this will create emails.db file in your project
DATABASE_URL = "sqlite:///emails.db"

engine = create_engine(DATABASE_URL, echo=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# Email table
class Email(Base):
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True, index=True)
    sender = Column(String(255))
    subject = Column(String(500))
    body = Column(Text)
    date = Column(String(100))
    sentiment = Column(String(50))
    priority = Column(String(50))
    response = Column(Text, nullable=True)  # AI response

# Create the table
if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("✅ Database and emails table created successfully!")
