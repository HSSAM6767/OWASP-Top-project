import os, tempfile, pytest
import app as project

@pytest.fixture()
def client(monkeypatch):
    fd,path=tempfile.mkstemp()
    os.close(fd)
    monkeypatch.setattr(project,"DB",path)
    project.init_db()
    project.app.config.update(TESTING=True,SECRET_KEY="test-key")
    with project.app.test_client() as c:
        yield c
    os.unlink(path)

def reg(c,u,p):
    return c.post("/register",json={"username":u,"password":p})

def login(c,u,p):
    return c.post("/login",json={"username":u,"password":p})

def test_password_is_not_plain_text(client):
    reg(client,"sam","ExamplePass123!")
    with project.connect() as db:
        row=db.execute("SELECT password_hash FROM users WHERE username=?",("sam",)).fetchone()
    assert row["password_hash"] != "ExamplePass123!"

def test_user_cannot_read_another_users_task(client):
    reg(client,"alice","AlicePass123!")
    reg(client,"bob","BobPass123!")
    login(client,"bob","BobPass123!")
    task=client.post("/tasks",json={"title":"Bob private task"}).get_json()
    login(client,"alice","AlicePass123!")
    assert client.get(f"/tasks/{task['id']}").status_code == 404

def test_sql_like_text_is_data(client):
    reg(client,"sam","ExamplePass123!")
    login(client,"sam","ExamplePass123!")
    r=client.get("/users?username=%27%20OR%20%271%27%3D%271")
    assert r.get_json()["count"] == 0

def test_debug_is_off():
    assert project.app.config["DEBUG"] is False
