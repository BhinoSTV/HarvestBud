from flask import Flask, render_template

from cafsd_site import bp as cafsd_bp

app = Flask(__name__)
app.register_blueprint(cafsd_bp)


@app.route("/")
def BinoCent():
    return render_template('home.html')


@app.route('/about_me')
def about_me():
    return render_template('AboutMe.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)
