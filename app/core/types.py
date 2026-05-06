from fastapi import FastAPI
from starlette.datastructures import State


class AcuronFastAPI(FastAPI):
    state = State

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
