from mysql import connector
from modules.dbconfig import Config
from hashlib import sha256
import random
from flask_mail import Mail,Message
from modules.MeritMatrixModel import main
import json
import sqlite3
from modules.dbconfig import MailConfig

class Database:
    def __init__(self,app):
        mysql = connector
        config = Config()

        app.config['MYSQL_DATABASE_HOST'] = config.MYSQL_HOST
        app.config['MYSQL_DATABASE_PORT'] = config.MYSQL_PORT
        app.config['MYSQL_DATABASE_DB'] = config.MYSQL_DB
        app.config['MYSQL_DATABASE_USER'] = config.MYSQL_USER
        app.config['MYSQL_DATABASE_PASSWORD'] = config.MYSQL_PASSWORD
        
        self.conn = mysql.connect(
            host = config.MYSQL_HOST,
            database = config.MYSQL_DB,
            user = config.MYSQL_USER,
            password = config.MYSQL_PASSWORD
        )
        cursor = self.conn.cursor()
        cursor.execute('''
                        CREATE TABLE IF NOT EXISTS users(
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            email VARCHAR(225) NOT NULL UNIQUE,
                            password VARCHAR(225) NOT NULL
                        )
                    ''')
        
        cursor.execute('''
                        CREATE TABLE IF NOT EXISTS watchlist(
                            email VARCHAR(225) NOT NULL,
                            Name VARCHAR(300) NOT NULL,
                            Id INT(20) NOT NULL,
                            Branch  VARCHAR(100) NOT NULL,
                            Cutoff VARCHAR(10) NOT NULL,
                            Code INT(10) NOT NULL,
                            Url VARCHAR(300) NOT NULL
                        )
                    ''')
        
        cursor.execute('''
                      CREATE TABLE IF NOT EXISTS problemForm(
                          id INT AUTO_INCREMENT PRIMARY KEY,
                          email VARCHAR(225) NOT NULL,
                          content VARCHAR(700) NOT NULL
                      ) 
                       ''')
        
        cursor.execute('''
                      CREATE TABLE IF NOT EXISTS admin(
                          id INT AUTO_INCREMENT PRIMARY KEY,
                          email VARCHAR(225) NOT NULL,
                          name VARCHAR(225) NOT NULL,
                          password VARCHAR(225) NOT NULL
                      ) 
                       ''')
        self.conn.commit()
        
    def encrypt(self,password:str):
        encode_sha256 = sha256()
        password = encode_sha256.update(password.encode('utf-8'))
        encrypt_password = encode_sha256.hexdigest()
        return encrypt_password
        
    def signup(self,email:str,password:str):
        try:
            cursor = self.conn.cursor()
            if self.userExists(email):
                enc_password = self.encrypt(password)
                cursor.execute('''
                                INSERT INTO users(email,password) VALUES (%s,%s); 
                            ''',(email,enc_password,))
            else:
                return False
            self.conn.commit()
            return True
        
        except Exception as e:
            return e
        
    def login(self,email:str,password:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT password FROM users WHERE email=%s;
                           ''',(email,))
            
            cred = cursor.fetchall()
            
            if cred:
                if self.encrypt(password) == cred[0][0]:
                    return True
                else:
                    return False
            else:
                return False
        except Exception as e:
            return False
        
    def userExists(self,email:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT * FROM users WHERE email=%s; 
                           ''',(email,))
            data = cursor.fetchall()
            if data:
                return False
            else:
                return True
            
        except Exception as e:
            return e
        
    def showWatchList(self,email:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT Name,Id,Code,Branch,Cutoff,Url FROM watchlist WHERE email=%s;
                           ''',(email,))
            watchlist_data = cursor.fetchall()
            if watchlist_data:
                return watchlist_data
            else:
                return False
        except Exception as e:
            return "No data found. Server Error"
        
    def insertWatchList(self,email:str,name:str,id:int,code:int,branch:str,url:str,cutoff:float):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           SELECT code,id FROM watchlist WHERE email=%s AND id=%s;
                           ''',(email,id,))
            
            data = cursor.fetchall()
            if data:
                return True
            
            cursor.execute('''
                        INSERT INTO watchlist(Id,email,Name,Code,Branch,Cutoff,Url) VALUES(%s,%s,%s,%s,%s,%s,%s);
                        ''',(id,email,name,code,branch,cutoff,url))
            self.conn.commit()
            return True
        except Exception as e:
            print(e)
            return False
        
    def removeWatchList(self,email:str,id:int):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                           DELETE FROM watchlist WHERE Id=%s AND email=%s;
                           ''',(id,email))
            self.conn.commit()
            return True
        except Exception as e:
            return False
        
    def insertProblem(self,email:str,content:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          INSERT INTO problemForm(email,content) VALUES(%s,%s); 
                           ''',(email,content))
            self.conn.commit()
            return True
        except Exception as e:
            return False
        
    def showUsers(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT * FROM  users;
                           ''')
            data = cursor.fetchall()
            return data
        except Exception as e:
            return None
        
    def showComplaint(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT * FROM  problemform;
                           ''')
            data = cursor.fetchall()
            return data
        except Exception as e:
            return None
        
    def addAdmin(self,name:str,email:str,password:str):
        try:
            cursor = self.conn.cursor()
            if self.adminExist(email):
                return False
            else:
                cursor.execute('''
                            INSERT INTO admin(name,email,password) VALUES (%s,%s,%s);
                            ''',(name,email,self.encrypt(password)))
                self.conn.commit()
                return True
        except Exception as e:
            return False
        
    def showAdmin(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT * FROM  admin;
                           ''')
            data = cursor.fetchall()
            return data
        except Exception as e:
            return None
        
    def adminExist(self,email:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                          SELECT * FROM admin WHERE email=%s; 
                           ''',(email,))
            data = cursor.fetchall()
            if data:
                return True
            else:
                return False
        except Exception as e:
            return None
        
    def Update(self,email:str,password:str):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                         UPDATE admin SET password=%s WHERE email=%s;  
                           ''',(self.encrypt(password),email))
            self.conn.commit()
            return True
        except Exception as e:
            return False
            
            
        
        
        
class MailSystem:
    def __init__(self,app,email:str,subject:str,type:str):
        config = MailConfig()
        
        app.config['MAIL_SERVER'] = config.EMAIL_SERVER
        app.config['MAIL_PORT'] = config.EMAIL_PORT
        app.config['MAIL_USE_TLS'] = True
        app.config['MAIL_USERNAME'] = config.EMAIL_USERNAME
        app.config['MAIL_PASSWORD'] = config.EMAIL_PASSWORD
        app.config['MAIL_DEFAULT_SENDER'] = 'msbtemeritmatrix@gmail.com'
        app.config['MAIL_DEBUG'] = False
        
        self.mail = Mail(app)
        self.email = email
        self.body = self.Body(type)['body']
        self.subject = subject
        
    def Send(self):
        msg = Message(self.subject,
                      recipients=[self.email]
                      )
        msg.body = self.body
        try:
            self.mail.send(msg)
            return self.otp
        except Exception as e:
            return False
        
    def Body(self,type):
        if type=="otp":
            self.otp = self.generateOTP()
            return {"body":f'''
                    Dear User,
                    For security purpose, please use the following One-Time Password (OTP) to complete your authentication:
                    
                    OTP: {self.otp}
                    
                    This OTP is valid for 5 minutes. Do not share this code with anyone. If you did not request this OTP, please ignore this email or contact our support team immediately.

                    Best regards,
                    Merit Matrix.
                '''}
            
    def generateOTP(self):
        otp = [str(random.randint(0,9)) for _ in range(6)]
        otp = int(''.join(otp))
        return otp
           

class MMModel:
    def __init__(self,percent:float,category:str,branch:str):
        self.percent = float(percent)
        self.category = category
        self.branchName = branch
        with open(r'modules\\college_mapping.json','r') as file:
            data = json.load(file)
            self.branch = data[branch]
            
    def collegeData(self,collegeID:list):
        connection = sqlite3.connect('modules\\Dataset.db')
        cursor = connection.cursor()
        details = []
        for id in collegeID:
            cursor.execute(f'''
            SELECT Id,Code,{self.category},Branch,Url FROM Dataset WHERE Id=?;
                ''',(id,))

            data = cursor.fetchall()
            if self.branchName == data[0][3]:
                details.append(data)   
        return details
        
    def predict(self):
        output = main(self.category,self.percent,self.branch)
        details = self.collegeData(output)
        return details
    
        
class GetCode:
    def getCode(self,code):
        if code=="login":
            return '''
            <div class="sub-container">
                <h1>Login</h1>
                <div class="email">
                    <input type="text" class="email-input" required id="email" placeholder="your@email.com">
                    <i class="fa-solid fa-envelope"></i>
                </div>
                <div class="password">
                    <input type="password" class="password-input" required id="password" placeholder="enter your password">
                    <i class="fa-solid fa-eye-slash" onclick="togglePassword()" id="password-eye"></i>
                </div>
                <div class="forget-have-account">
                    <a class="forgot-pass" id="forgot-pass"><span style="cursor: default;">Forgot Password?</span></a>
                    <a class="have-account" id="have-account"><span onclick="signupTab()" style="cursor: default;">Don't have account?</span></a>
                </div>
                <div class="submit-btn">
                    <button type="submit" class="submit" id="submit" onclick="loginCheckData()">SUBMIT</button>
                </div>
            </div>
        '''
        
        elif code=="signup":
            return '''
            <div class="sub-container">
                <h1>Signup</h1>
                <div class="email">
                    <input type="text" class="email-input" required id="email" placeholder="your@email.com">
                    <i class="fa-solid fa-envelope"></i>
                </div>
                <div class="password">
                    <input type="password" class="password-input" required id="password" placeholder="enter your password">
                    <i class="fa-solid fa-eye-slash" onclick="togglePassword()" id="password-eye"></i>
                </div>
                <div class="password">
                    <input type="password" class="password-input" required id="confirm-password" placeholder="enter your password again">
                    <i class="fa-solid fa-eye-slash" onclick="confirmPasswordToggle()" id="confirm_password-eye"></i>
                </div>
                <div class="forget-have-account">
                    <a class="have-account" id="have-account"><span onclick="loginTab()" style="cursor:default;margin: 0px 0px 0px 18px;">Already have account?</span></a>
                </div>
                <div class="submit-btn">
                    <button type="submit" class="submit" id="submit" onclick="signupSubmitData()">SUBMIT</button>
                </div>
            </div>
        '''
        
        elif code=="email_verif":
            return '''
            <div class="sub-container" id="login-signup-container">
                <h1 style="font-family: 'Poppins', sans-serif; position:relative;bottom:90px;">Email Verification</h1>
                <div class="email-verif-msg" style="margin-left:20px;margin-right:20px;">
                    <span style="font-family: 'Poppins', sans-serif; position:relative;bottom:60px;font-size:16px;text-align:center;">*An OTP and Username has been sent to your email address. Please enter it below to proceed.</span>
                </div>

                <div class="otp-input" style="width:90%;position:relative;bottom:20px;">
                    <input type="text" required placeholder="enter otp" id="otp" style="width:100%;border:none;border-bottom:2px solid black;outline:none;height:25px;font-size:15px;padding-left:5px;">
                    <div class="timer" id="timer" style="display: flex;justify-content:space-between;margin-top:5px;">
                        <span id="timer-time" style="font-family: 'Poppins', sans-serif;font-size:14px;cursor:default">05:00</span>
                        <button id="resend" style="background-color: transparent;border:none;outline:none;font-family: 'Poppins', sans-serif;font-size:14px;" onmouseover="this.style.color='orange';" onmouseout="this.style.color='black';" disabled onclick="resend()">Resend</button>
                    </div>
                </div>
                <button id="SubmitOTP" style="width:150px;height:22px;position:relative;top:20px;background-color:black;color:white;border:2px solid orange;border-radius:5px;font-family: 'Poppins', sans-serif;" onclick="checkOTP()">SUBMIT</button>
            </div>
        '''
        