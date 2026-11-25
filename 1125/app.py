from flask import Flask, render_template

app = Flask(__name__, template_folder=".")


@app.route("/")
def profile():
    user_profile = {
        "name": "Justus",
        "initials": "J",
        "title": "Computer Science Student & Web Developer",
        "location": "Taiwan",
        "bio": (
            "Passionate about building clean web applications, learning computer "
            "architecture, and exploring backend development with Python and Flask."
        ),
        "skills": ["Python", "Flask", "HTML & CSS", "JavaScript", "C / Assembly"],
        "email": "hasaki@hasaki.idv.tw",
        "github": "https://github.com/cloud-driver",
    }
    return render_template("index.html", **user_profile)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
