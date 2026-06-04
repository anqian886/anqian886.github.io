from flask import Flask, render_template, request, session, jsonify
import pymysql
from functools import wraps
import datetime

# 数据库配置
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PWD = '123456'
DB_NAME = 'anime_db'

app = Flask(__name__)
app.secret_key = "anime2025project123"


# 数据库连接
def get_db_conn():
    conn = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PWD,
        database=DB_NAME,
        charset='utf8mb4'
    )
    return conn


# 自动创建评论表（修复外键错误）
def init_comment_table():
    conn = get_db_conn()
    cur = conn.cursor()
    # 先删除可能存在的旧表
    cur.execute("DROP TABLE IF EXISTS comment;")
    # 重新创建表，只保留user_id外键
    cur.execute("""
                CREATE TABLE comment
                (
                    id          INT AUTO_INCREMENT PRIMARY KEY,
                    user_id     INT         NOT NULL,
                    anime_id    VARCHAR(20) NOT NULL,
                    content     TEXT        NOT NULL,
                    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES user (id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                """)
    conn.commit()
    cur.close()
    conn.close()


# 启动时初始化评论表
init_comment_table()

# 所有动漫信息（完整保留，后台添加的会自动追加）
anime_all = {
    "anime01": {"name": "埃罗芒阿老师",
                "img": "https://i0.hdslb.com/bfs/bangumi/a223b1376633625be1cd214c34d8bf34a1e03770.jpg",
                "category": "cure"},
    "anime02": {"name": "某科学的超电磁炮 第一季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/aad797f1f0212aba5578a1ed1c992ef1b9ff7c4b.jpg",
                "category": "power"},
    "anime03": {"name": "某科学的超电磁炮 第二季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/090d4aa97754d1d80206e461eb633b28b9deed07.jpg",
                "category": "power"},
    "anime04": {"name": "某科学的超电磁炮 第三季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/85c6e348a00a54d0b86d538efb186e006a027e21.png",
                "category": "power"},
    "anime05": {"name": "Charlotte",
                "img": "https://i0.hdslb.com/bfs/bangumi/9c3e77244687a81e4b75e88ec22eeb8dbaa26380.jpg@240w_321h.webp",
                "category": "suspense"},
    "anime06": {"name": "徒然喜欢你",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/cb4dde6d68cf3a826538d84925e123a1148b779d.png@240w_321h.webp",
                "category": "love"},
    "anime07": {"name": "我的青春恋爱物语第一季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/8d1200b8c8b795dd3a7baae33afcec42fbd1947c.png@660w_884h.webp",
                "category": "love"},
    "anime08": {"name": "我的青春恋爱物语第二季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/8844c9bea1c5ff2371b47181785084c9650a1402.png@660w_884h.webp",
                "category": "love"},
    "anime09": {"name": "我的青春恋爱物语第三季",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/82d628408f5472f1440982e880b0b4f0146862ad.png@660w_884h.webp",
                "category": "love"},
    "anime10": {"name": "Fate/stay night",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/e67e09c9e48a32371a81100e0f65a61b18aabb24.png@240w_321h.webp",
                "category": "fate"},
    "anime11": {"name": "Fate/Zero",
                "img": "https://i0.hdslb.com/bfs/bangumi/46a9b18f6f7b08e30a781cf1b44594f1fb2c9e64.jpg@240w_321h.webp",
                "category": "fate"},
    "anime12": {"name": "路人女主的养成方法",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/20ee5a611f71b848d2136aa93ad8fbf5d1b2b23a.png@240w_321h.webp",
                "category": "love"},
    "anime13": {"name": "EVA 新世纪福音战士",
                "img": "https://i0.hdslb.com/bfs/bangumi/03cd3e02df47b9200cf566c1d4048baf26f504c8.jpg@240w_321h.webp",
                "category": "eva"},
    "anime14": {"name": "终结的炽天使",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/1540c4050bd0f9ba48f59d9c1056acf1d6e26492.jpg@240w_321h.webp",
                "category": "power"},
    "anime15": {"name": "月刊少女野崎君",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/e59dd0bbcf46677eaa4a99602ed82cd56be55da2.png@240w_321h.webp",
                "category": "love"},
    "anime16": {"name": "龙与虎",
                "img": "https://i0.hdslb.com/bfs/bangumi/144910805f172d16c5f544f43939a05d8ca20576.jpg@240w_321h.webp",
                "category": "love"},
    "anime17": {"name": "Fate/Apocrypha",
                "img": "https://i0.hdslb.com/bfs/bangumi/1804e361cc9fefad1fd8be8245f3b35ff685ae1a.jpg@240w_321h.webp",
                "category": "fate"},
    "anime18": {"name": "卫宫家今天的饭",
                "img": "https://i0.hdslb.com/bfs/bangumi/f24f032372642f35257f66478ccfa51800b504a8.jpg@240w_321h.webp",
                "category": "cure"},
    "anime19": {"name": "龙王的工作！",
                "img": "https://i0.hdslb.com/bfs/bangumi/b0207dd5dd7a1ce700b9e8f4dbbcfe03c922be6a.jpg@240w_321h.webp",
                "category": "cure"},
    "anime20": {"name": "玉子市场",
                "img": "https://i0.hdslb.com/bfs/bangumi/67da3dae76e526a925b78b1d8abe21c870333491.jpg@240w_321h.webp",
                "category": "cure"},
    "anime21": {"name": "Re：创造主",
                "img": "https://i0.hdslb.com/bfs/bangumi/3944fe0b84a5763cde6b0573773b89ba86b4321d.jpg@240w_321h.webp",
                "category": "suspense"},
    "anime22": {"name": "魔法少女小圆",
                "img": "https://i0.hdslb.com/bfs/bangumi/image/7fcaa0e98b561611538ae4deba7949cec4ca39a8.png@240w_321h.webp",
                "category": "suspense"},
    "anime23": {"name": "魔法禁书目录 第一季",
                "img": "https://i0.hdslb.com/bfs/bangumi/85ecf86a69c6f337ec7762922471eaf63020b26f.jpg@240w_321h.webp",
                "category": "power"},
}


# 首页
@app.route('/')
def index():
    login_user = session.get("username", "")
    return render_template('index.html', login_user=login_user, anime_list=anime_all.items())


# 获取收藏列表
@app.route('/get_fav', methods=["GET"])
def get_fav():
    if "userid" not in session:
        return jsonify({"code": 0, "msg": "未登录", "data": []})
    uid = session["userid"]
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("select anime_id from user_follow where user_id=%s", (uid,))
    res = cur.fetchall()
    cur.close()
    conn.close()
    data = []
    for aid, in res:
        if aid in anime_all:
            data.append({"aid": aid, "name": anime_all[aid]["name"], "img": anime_all[aid]["img"]})
    return jsonify({"code": 1, "data": data})


# 登录
@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        uname = request.form.get("username")
        pwd = request.form.get("password")
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("select id,username,role from user where username=%s and password=%s", (uname, pwd))
        res = cur.fetchone()
        cur.close()
        conn.close()
        if res:
            session["userid"] = res[0]
            session["username"] = res[1]
            session["role"] = res[2]
            return "<script>alert('登录成功');location='/'</script>"
        else:
            return "<script>alert('账号密码错误');history.back()</script>"
    return render_template("auth.html")


# 注册
@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        uname = request.form.get("username")
        pwd = request.form.get("password")
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("insert into user(username,password) values(%s,%s)", (uname, pwd))
        conn.commit()
        cur.close()
        conn.close()
        return "<script>alert('注册成功，请登录');location='/login'</script>"
    return render_template("auth.html")


# 收藏/取消收藏
@app.route('/follow', methods=["POST"])
def follow():
    if "userid" not in session:
        return "nologin"
    uid = session["userid"]
    aid = request.form.get("animeid")
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("select id from user_follow where user_id=%s and anime_id=%s", (uid, aid))
    res = cur.fetchone()
    if res:
        cur.execute("delete from user_follow where user_id=%s and anime_id=%s", (uid, aid))
        conn.commit()
        cur.close()
        conn.close()
        return "del"
    else:
        cur.execute("insert into user_follow(user_id,anime_id) values(%s,%s)", (uid, aid))
        conn.commit()
        cur.close()
        conn.close()
        return "add"


# 退出登录
@app.route('/logout')
def logout():
    session.clear()
    return "<script>location='/'</script>"


# ====================== 管理员后台接口 ======================
# 管理员权限验证装饰器
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "userid" not in session or session.get("role", 0) != 1:
            return "<script>alert('无管理员权限');location='/'</script>"
        return f(*args, **kwargs)

    return decorated_function


# 管理员后台页面
@app.route('/admin')
@admin_required
def admin():
    return render_template('admin.html', login_user=session.get("username", ""))


# 获取所有用户
@app.route('/admin/users', methods=["GET"])
@admin_required
def get_all_users():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, username, role FROM user")
    users = cur.fetchall()
    cur.close()
    conn.close()
    user_list = []
    for user in users:
        user_list.append({"id": user[0], "username": user[1], "role": user[2]})
    return jsonify({"code": 1, "data": user_list})


# 删除用户
@app.route('/admin/delete_user', methods=["POST"])
@admin_required
def delete_user():
    user_id = request.form.get("user_id")
    if int(user_id) == session["userid"]:
        return "不能删除自己"
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM user WHERE id=%s", (user_id,))
    cur.execute("DELETE FROM user_follow WHERE user_id=%s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()
    return "ok"


# 获取所有动漫
@app.route('/admin/animes', methods=["GET"])
@admin_required
def get_all_animes():
    anime_list = []
    for aid, info in anime_all.items():
        anime_list.append({
            "aid": aid,
            "name": info["name"],
            "img": info["img"],
            "category": info.get("category", "all")
        })
    return jsonify({"code": 1, "data": anime_list})


# 添加动漫
@app.route('/admin/add_anime', methods=["POST"])
@admin_required
def add_anime():
    aid = request.form.get("aid")
    name = request.form.get("name")
    img = request.form.get("img")
    category = request.form.get("category")
    if aid in anime_all:
        return "动漫ID已存在"
    anime_all[aid] = {"name": name, "img": img, "category": category}
    return "ok"


# 删除动漫
@app.route('/admin/delete_anime', methods=["POST"])
@admin_required
def delete_anime():
    aid = request.form.get("aid")
    if aid in anime_all:
        del anime_all[aid]
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM user_follow WHERE anime_id=%s", (aid,))
        cur.execute("DELETE FROM comment WHERE anime_id=%s", (aid,))
        conn.commit()
        cur.close()
        conn.close()
    return "ok"


# ====================== 播放页+评论接口 ======================
# 动漫播放详情页
@app.route('/detail/<aid>')
def detail(aid):
    login_user = session.get("username", "")
    uid = session.get("userid", 0)

    if aid not in anime_all:
        return "<script>alert('动漫不存在');location='/'</script>"

    anime_info = anime_all[aid]
    bv_id = aid.replace("anime", "")

    # 查询当前用户是否收藏了该动漫
    is_fav = False
    if uid != 0:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("select id from user_follow where user_id=%s and anime_id=%s", (uid, aid))
        if cur.fetchone():
            is_fav = True
        cur.close()
        conn.close()

    return render_template('detail.html',
                           login_user=login_user,
                           anime=anime_info,
                           aid=aid,
                           bv_id=bv_id,
                           is_fav=is_fav)


# 添加评论
@app.route('/add_comment', methods=["POST"])
def add_comment():
    if "userid" not in session:
        return "nologin"
    uid = session["userid"]
    aid = request.form.get("animeid")
    content = request.form.get("content").strip()

    if not content:
        return "内容不能为空"

    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("insert into comment(user_id,anime_id,content) values(%s,%s,%s)", (uid, aid, content))
    conn.commit()
    cur.close()
    conn.close()
    return "ok"


# 获取评论列表（返回评论ID）
@app.route('/get_comments/<aid>', methods=["GET"])
def get_comments(aid):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("""
                SELECT c.id, u.username, c.content, c.create_time
                FROM comment c
                         JOIN user u ON c.user_id = u.id
                WHERE c.anime_id = %s
                ORDER BY c.create_time DESC
                """, (aid,))
    comments = cur.fetchall()
    cur.close()
    conn.close()

    comment_list = []
    for comment in comments:
        comment_list.append({
            "id": comment[0],
            "username": comment[1],
            "content": comment[2],
            "time": comment[3].strftime("%Y-%m-%d %H:%M")
        })
    return jsonify({"code": 1, "data": comment_list})


# 删除评论（只能删除自己的评论）
@app.route('/delete_comment', methods=["POST"])
def delete_comment():
    if "userid" not in session:
        return "nologin"
    uid = session["userid"]
    comment_id = request.form.get("comment_id")

    conn = get_db_conn()
    cur = conn.cursor()
    # 验证评论是否属于当前用户
    cur.execute("SELECT user_id FROM comment WHERE id=%s", (comment_id,))
    res = cur.fetchone()

    if not res or res[0] != uid:
        cur.close()
        conn.close()
        return "只能删除自己的评论"

    cur.execute("DELETE FROM comment WHERE id=%s", (comment_id,))
    conn.commit()
    cur.close()
    conn.close()
    return "ok"


if __name__ == '__main__':
    app.run(debug=True)