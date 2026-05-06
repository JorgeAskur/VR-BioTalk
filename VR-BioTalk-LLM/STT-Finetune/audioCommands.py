import os
import boto3

polly_client = boto3.Session(
                aws_access_key_id="YOUR_ACCESS_KEY",                     
    aws_secret_access_key="YOUR_SECRET_KEY",
    region_name='us-east-1').client('polly')

voices = {}
i = 0

for line in open("voicePresets.txt"):
    print(line.strip())
    voices[i] = line.strip()
    i += 1
    

def getAudio(words, fileName):
    accentPath = "voicePresets.txt"
    audioPresets = open(accentPath, 'r')
    line = audioPresets.readline() # Read the first line

    # Loop through the rest of the file and print each line
    while line:
        audioFile = open('audioData//'+ fileName.strip(".txt") +'.mp3', 'wb')
        i = int(fileName.strip(".txt").split("_")[1])
        settings = voices[i].split(" ")
        voice = settings[0]
        engine = settings[1].replace("\n", "")
        response = polly_client.synthesize_speech(VoiceId=voice,
                        OutputFormat='mp3', 
                        Text = command,
                        Engine = engine)
        audioFile.write(response['AudioStream'].read())
        line = audioPresets.readline()
        audioFile.close()
        i += 1
    audioPresets.close()

def getCommand(fileName):
    file = open(fileName, "r")
    ret = file.read()
    file.close()
    return ret

    

if __name__ == "__main__":    
    path = "cmds_VRBT_plots"

    for x in os.listdir(path):
        if x.endswith(".txt"):
            command = getCommand(path + "//" + x)
            command = command.replace("\n", "")
            
            getAudio(command, x)