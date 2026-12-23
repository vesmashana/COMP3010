import os
from fastapi.testclient import TestClient
from core.main import app
from core.evaluation.eval_instructions import lab2


#1. prompt fortis and receive reply
#2. send other LLM the reply+predefined output format
#3. once done 5 repeats, call LLM again to combine the outputs

#evaluation done the way that fortis self-tests work

#uploading documents cannot be done manually/only once
#because we don't want the model to retain engagement context
def conduct_tests(testdict):
    #each test dict(?) should have: 
    # - instructions: what to upload, what to ask, etc
    # - answer format for the LLM
    # - instructions how to fill the answer format
    # the above two can be in one data form?
    replies = []
    for i in range (5):
        #create new engagement, name not relevant
        
        #upload the file
        for path in testdict["filepaths"]:
            

        #prompt agent and get the response

        #cleanup - delete engagement

    for i in range (5):
        #iterate through the responses:
        #send to gemma: description of desired bhvr and response
        #tell gemma to evaluate the model's performance


    #send gemma all 5 of it's replies
    #tell it to output the complete list of bugs observed
    #incl. merge duplicates together
    #give it a very strict output format
    #which is like:
    #bugs: [
    #    {description, rate of occurrence, severity}
    #]
    #and tell it to order them top to bottom in criticality

if __name__ == "__main__":
