############ College Details like name,code,etc #################
#(\d+) - ([\w\s]+), ([\w\s]+)\n(\d+) - ([\w\s]+) : (\w+)

############ Caste Category like open,obc,sc,st #################
#NGOPENH.*

############ Caste Category Percent #############################
#\((\d+\.\d+)\)

############ Branch Name Extract ################################
#(\d+ - \w+.*)
#(\d+ \w+.*)


import pdfplumber
import re
import pandas as pd
from tqdm import tqdm
from sklearn.preprocessing import LabelEncoder
import json
import sqlite3

govt_college_detail_pattern = r"(\d+) - ([\w\s]+), ([\w\s]+)\n(\d+) - ([\w\s]+) : (\w+)"
pvt_college_detail_pattern = r"(\d+\w+\s-.*)"
category_cate_name = r"NGOPENH.*"
caste_percent = r"\((\d+\.\d+)\)"
category_percent_append = []
college_details = []
college_codes = []
college_branch = []

def extractCategory(category_percent:dict,code:int):
    category = {
        "Code": "",
        "OPEN": "",
        "OBC": "",
        "SC": "",
        "ST": "",
    }

    if "NGOPENH" in category_percent:
        category["OPEN"] = category_percent["NGOPENH"]

    if "NGOBCH" in category_percent:
        category["OBC"] = category_percent["NGOBCH"]
    else:
        category["OBC"] = None

    if "NGSCH" in category_percent:
        category["SC"] = category_percent["NGSCH"]
    elif "NGSTH" in category_percent:
        category["SC"] = float(category_percent["NGSTH"]) + 8.0
    else:
        category["SC"] = None

    if "NGSTH" in category_percent:
        category["ST"] = category_percent["NGSTH"]
    elif "NGSCH" in category_percent:
        category["ST"] = float(category_percent["NGSCH"]) - 8.0
    else:
        category["ST"] = None
    category["Code"] = code

    category_percent_append.append(category)


def dataSet():
    df = pd.DataFrame(category_percent_append)
    df["Branch"] = college_branch
    
    label_encoding = LabelEncoder()
    df["BranchId"] = label_encoding.fit_transform(df["Branch"])
    df.to_csv("Dataset.csv",index=True)
    branch_mapping = dict(zip(label_encoding.classes_,range(len(label_encoding.classes_))))
    with open('college_mapping.json','w') as file:
        json.dump(branch_mapping,file,indent=4)


def extractCollegeCode(college_data:tuple):
    if isinstance(college_data[0],tuple):
        data = ' '.join(college_data[0])
    else:
        data = ''.join(college_data)
    
    data = data.split(' ')
    college_codes.append(data[0])
    return int(data[0])


def extractCollegeBranch(college_data:tuple):
    if isinstance(college_data[0],tuple):
        data = ' '.join(college_data[0])
        pattern = r"(\d+)"
        branch = re.split(pattern,data)
        branch = branch[-1].split('\n')
        branch = branch[0]
    else:
        data = ''.join(college_data)
        branch = data.split('-')
        branch = branch[-1]
    college_branch.append(branch)
    
def collegeLinks():
    df = pd.read_csv("Dataset.csv")
    code = df["Code"]
    urls = []
    for i in code:
        url = f"https://approval23.dtemaharashtra.gov.in/Public/InstituteSummary?InstituteID={i}"
        urls.append(url)

    df["Url"] = urls
    df.to_csv("Dataset.csv",index=False)
    
    
def toDatabase():
    connection = sqlite3.connect('Dataset.db')
    cursor = connection.cursor()
    df = pd.read_csv('Dataset.csv')
    df.to_sql('Dataset',con=connection,index=False,if_exists='replace')
    
    connection.commit()
    connection.close()
    print("Data written to Database")
    
toDatabase()

def main():
    count = 0
    with pdfplumber.open("dataset.pdf") as pdf:
        for page in tqdm(pdf.pages):
            pages_text_extracted = page.extract_text()
            if "NGOPENH" in pages_text_extracted and "NGOBCH" in pages_text_extracted and "NGSCH" in pages_text_extracted:

                if re.findall(govt_college_detail_pattern,pages_text_extracted):
                    college_detail = re.findall(govt_college_detail_pattern,pages_text_extracted)
                else:
                    college_detail = re.findall(pvt_college_detail_pattern,pages_text_extracted)

                if "NGOPENH" in pages_text_extracted and "NGOBCH" in pages_text_extracted and "NGSCH" in pages_text_extracted:
                    category_details = re.findall(category_cate_name,pages_text_extracted)
                    category_details = category_details[0].split(" ")
                    college_details.append(college_detail)

                    percent_extract = re.findall(caste_percent,pages_text_extracted)
                    percent_extract = [float(num) for num in percent_extract]
                    category_caste_percent = dict(zip(category_details,percent_extract))
                    
                    code = extractCollegeCode(college_detail)
                    extractCategory(category_caste_percent,code)
                    extractCollegeBranch(college_detail)

        print("Length of percent ",len(category_percent_append))
        print("Length of college details ",len(college_details))
        print("Length of college branch ",len(college_branch))
        dataSet()
        collegeLinks()

# main()