import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import LabelEncoder
import random
import numpy as np
import warnings
from time import time

data = pd.read_csv(r"modules\Dataset.csv")
branch_mapping_code = {' Agricultural Engineering': 0, ' Architecture': 1, ' Artificial Intelligence (AI)': 2, ' Artificial Intelligence (AI) and Machine Learning': 3, ' Automation and Robotics': 4, ' Automobile Engineering': 5, ' Chemical Engineering': 6, ' Civil Engineering': 7, ' Civil and Rural Engineering': 8, ' Cloud Computing and Big Data': 9, ' Computer Engineering': 10, ' Computer Engineering [Approved New Course]': 11, ' Computer Engineering and IOT': 12, ' Computer Science and Engineering': 13, ' Computer Science and Information Technology': 14, ' Computer Technology': 15, ' Electrical Engineering': 16, ' Electronics Engineering': 17, ' Electronics Production & Maintenance': 18, ' Electronics and Communication Engineering': 19, ' Electronics and Computer Engineering': 20, ' Electronics and Telecommunication Engg': 21, ' Industrial Electronics': 22, ' Information Technology': 23, ' Instrumentation Engineering': 24, ' Instrumentation and Control Engineering': 25, ' Interior Design': 26, ' Mechanical Engineering': 27, ' Mechatronics': 28, ' Polymer Technology': 29, ' Production Engineering': 30, ' Textile Engineering': 31}

warnings.filterwarnings("ignore")

class Model:
    def __init__(self,category:str,branch:int=None):
        self.branch = branch
        if branch is not None:
            if category == "OPEN":
                features = ["OPEN","BranchId"]
                X = data[features]
            elif category == "SC":
                features = ["SC","BranchId"]
                X = data[features]
            elif category == "ST":
                features = ["ST","BranchId"]
                X = data[features]
            elif category == "OBC":
                features = ["OBC","BranchId"]
                X = data[features]
            else:
                features = ["OPEN","BranchId"]
                X = data[features]
        else:
            if category == "OPEN":
                X = data["OPEN"].to_frame()
            elif category == "SC":
                X = data["SC"].to_frame()
            elif category == "ST":
                X = data["ST"].to_frame()
            elif category == "OBC":
                X = data["OBC"].to_frame()
            else:
                X = data["OPEN"].to_frame()

        Y = data["Id"].to_frame()
        x_train,x_test,y_train,y_test = train_test_split(X,Y,test_size=0.2,random_state=42)
        self.model = DecisionTreeClassifier()
        self.model.fit(x_train,y_train)

    def predict(self,percent):
        y_pred = self.model.predict(np.array([[percent,self.branch]]))
        return y_pred[0]


def main(category:str,per:float,branch:int=None):
    random_per = [0.2,0.3,0.4,0.5,0.6,0.7]
    mod = Model(category,branch)
    percent = per
        
    output = []
    timestamp = time()+4
    while True:
        if time() > timestamp:
            break
        
        if len(output) < 10:
            id = mod.predict(percent)
            if id.item() not in output:
                output.append(id.item())
                per_diff = random.choice(random_per)
        else:
            break
        percent = percent-per_diff
    return output
