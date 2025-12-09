import os

class Config:
    SECRET_KEY = 'change-this'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///billsplitter.sqlite'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
