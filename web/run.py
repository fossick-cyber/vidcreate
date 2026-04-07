"""Launch the vidcreate web control panel."""

import uvicorn
from web.config import HOST, PORT

if __name__ == "__main__":
    uvicorn.run("web.app:app", host=HOST, port=PORT, reload=True)
