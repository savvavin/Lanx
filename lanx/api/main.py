from fastapi import FastAPI


app = FastAPI(title='LANX')


@app.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}
