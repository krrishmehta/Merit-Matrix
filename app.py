import flask
from flask import Flask,session,redirect,render_template,url_for,jsonify,request
from flask_login import LoginManager,login_required,login_user,logout_user,current_user,UserMixin
from modules.Security import Database,GetCode,MailSystem,MMModel
import time
import json
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv, find_dotenv
import os

load_dotenv(find_dotenv())
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
login_manager = LoginManager(app)
login_manager.login_view = "login"

db = Database(app)

class Users(UserMixin):
    def __init__(self,email):
        self.id = email
        
        
def instituteNameExtractor(url:str):
    tag = "ContentPlaceHolder1_lblInstituteName"
    response = requests.get(url)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text,'html.parser')
        element = soup.find(id=tag)
        return element.text if element else "Element not found"
    else:
        "Name not found"
        
        
@login_manager.user_loader
def load_user(email):
    if email:
        return Users(email)
    return None


def sendEmail(email):
    subject = "Your One-Time Password (OTP) for Secure Access"
    with app.app_context():
        mail = MailSystem(app,email,subject,'otp')
        otp = mail.Send()
        if 'otp_store' in session:
            session['otp_store'][email] = {'otp':otp,'expiry':time.time()+300}
            session.modified = True
        else:
            session['otp_store'] = {}
            session['otp_store'][email] = {'otp':otp,'expiry':time.time()+300}
            session.modified = True

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login',methods=['POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        isLogin = db.login(data['email'],data['password'])
        if isLogin:
            user = Users(data['email'])
            login_user(user)
            return jsonify({'redirect':True,'redirect_url':'/home'})
        else:
            return jsonify({'redirect':False})
        
    
@app.route('/signup',methods=['POST'])
def signup():
    data = request.get_json()
    isSignup = db.signup(data.get('email'),data.get('password'))
    if isSignup:
        sendEmail(data.get('email'))
        return jsonify({'redirect':True,'redirect_code':GetCode().getCode('email_verif')})
    else:
        return jsonify({'redirect':False})
    
    
@app.route('/emailverification',methods=['POST'])
def emailverification():
    data = request.get_json()
    email = request.get_json()['email']
    otp = request.get_json()['otp']
    exp_time = session['otp_store'][email]['expiry']
    if otp == session['otp_store'][email]['otp'] and time.time() > exp_time:
        return jsonify({"verification": False,"message":"OTP Expired"})
    
    if int(otp) == int(session['otp_store'][email]['otp']) and time.time() < exp_time:
        session['otp_store'].pop(email)
        session.modified = True
        return jsonify({"verification":True})
    else:
        return jsonify({"verification":False,"message":"Wrong OTP"})
    

@app.route('/home',methods=['POST','GET'])
@login_required
def home():
    with open(r'modules\\college_mapping.json','r') as file:
        branch = json.load(file)
    return render_template("home.html",branches = branch)


@app.route('/getcode',methods=['POST'])
def getcode():
    data = request.get_json()['type']
    code = GetCode().getCode(data)
    return jsonify({'code':code})


@app.route('/search',methods=['POST'])
@login_required
def search():
    data = request.get_json()
    detail = {
        'Id':'',
        'Code':'',
        'Url': '',
        'Branch': '',
        'Name': '',
        'Cutoff': ''
    }
    outputs = MMModel(data['percent'],data['category'],data['branch']).predict()
    details = []
    for output in outputs:
        detail['Branch'] = output[0][3]
        detail['Id'] = output[0][0]
        detail['Code'] = output[0][1]
        detail['Url'] = output[0][4]
        detail['Cutoff'] = output[0][2]
        detail['Name'] = instituteNameExtractor(detail['Url'])
        details.append(detail.copy())
    return jsonify(details)

        
@app.route('/watchlist',methods=['POST','GET'])
@login_required
def watchlist():
    if request.method == 'POST':
        data = request.get_json()
        if data['type'] == 'add':
            output = db.insertWatchList(current_user.get_id(),data['name'],data['Id'],data['code'],data['branch'],data['url'],data['cutoff'])
            if output:
                return jsonify({'wishlistadd':True})
            else:
                return jsonify({'wishlistadd':False})
        elif data['type'] == 'remove':
            output = db.removeWatchList(current_user.get_id(),data['id'])
            if output:
                return jsonify({'wishlistremove':True})
            else:
                return jsonify({'wishlistremove':False})
    watchlist_details = db.showWatchList(current_user.get_id())
    return render_template('watchlist.html',watchlist_details=watchlist_details)


@app.route('/contact',methods=['POST','GET'])
@login_required
def contact():
    if request.method == 'POST':
        form_data = request.get_json()
        output= db.insertProblem(form_data['email'],form_data['content'])
        if output:
            return jsonify({'submit':True})
        else:
            return jsonify({'submit':False})
    return render_template('contact.html')


@app.route('/aboutus',methods=['POST','GET'])
@login_required
def aboutus():
    return render_template('aboutus.html')


@app.route('/about',methods=['GET'])
def about():
    return render_template('about.html')

@app.route('/landcontact',methods=['POST','GET'])
def landcontact():
    return render_template('landcontact.html')

@app.route('/resend',methods=['POST'])
def resend():
    data = request.get_json()
    sendEmail(data.get('email'))
    return jsonify({'resend':True})

@app.route('/logout',methods=['GET'])
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('index'))

@app.route('/admin',methods=['POST','GET'])
def admin():
    pass

@app.route('/admin/user_data',methods=['GET','POST'])
def user_data():
    data = db.showUsers()
    return render_template("admin_user_data_base.html",usersdata=data)

@app.route("/admin/admin_data",methods=['GET','POST'])
def admin_data():
    data = db.showAdmin()
    return render_template("admin_data_base.html",details=data)

@app.route("/admin/user_complaint",methods=['GET','POST'])
def user_complaint():
    data = db.showComplaint()
    return render_template("admin_userComplaint.html",complaints=data)

@app.route('/admin/add_admin',methods=['GET','POST'])
def add_admin():
    if request.method=='POST':
        data = request.get_json()
        check = db.addAdmin(data['name'],data['email'],data['password'])
        return jsonify({'success':check})
    return render_template("add_admin.html")

@app.route('/admin/forgot_pass',methods=['POST','GET'])
def forgot_pass():
    if request.method == 'POST':
        data = request.get_json()
        output = db.Update(data['email'],data['password'])
        return jsonify({'success':output})
    return render_template("admin_forgot_pass.html")

if __name__ == '__main__':
    app.run(debug=True)