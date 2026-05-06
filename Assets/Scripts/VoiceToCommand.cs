using System;
using System.IO;
using System.Net.Sockets;
using System.Threading;
using UnityEngine;
using UnityEngine.UI;
using TMPro;
using UnityEngine.Serialization;
using Debug = UnityEngine.Debug;
using System.Collections.Generic;
using System.Collections;

public class VoiceToCommand : Singleton<VoiceToCommand>
{
    // make sure you have the server IP address here
    // If both machines are connected to the same WIFT,
    // then you can directly use the IPv4 address found in the setting.
    // If you connect your headset to the computer via hotspot (which i recommand),
    // you can use the *real* local address, something like a "192.168.137.1".
    // If you would like to have a remote connection, then you need to 
    // find the global IP address of your computer and ensure the ports are open in your router.
    // It's pretty complicated so I don't put the tutorial here
    
    public string serverIPAddress;

    [SerializeField]
    private int port = 65431; // should be the same port as the server, make sure it's open in your router
    // might need to close the firewall or add configurations to use the Unity editor

    private TcpClient client; // for information transfer
    private Thread listenerThread; // for listening for response
    private Thread recordingThread; // for recording audio
    private bool startRecording = false; // to start recording when supposed to
    private bool stopRecording = false;
    private Dispatcher dispatcher; // for memory access
    private bool applicationFinished; // to close the threads when application is closed
    private bool connectedToServer;

    [SerializeField] private CommandExecutor commandExecutor;
    [SerializeField] private SkyboxSelector skySelect;
    [SerializeField] private Skybox skybox;

    [SerializeField] private GameObject uploadIndicator;
    [SerializeField] private GameObject STTCommand;
    [SerializeField] private GameObject LLMOutput;
    [SerializeField] private GameObject micOn;
    [SerializeField] private GameObject micOff;

    private AudioClip userAudio;
    private string mic = "";
    private long startOfClip = 0;
    private long endOfClip = 0;

    private int c = 0;
    // Create Singleton object before threads are created
    void Awake()
    {
        dispatcher = Dispatcher.Instance;
    }

    void Start()
    {
        applicationFinished = false;
        try
        {
            client = new TcpClient(serverIPAddress, port); // trying to connect to the server
            connectedToServer = true;
        }
        catch (Exception e)
        {
            Debug.LogError(e.Message);
            connectedToServer = false;
        }

        if (connectedToServer)
        {
            listenerThread = new Thread(ConnectClient);
            listenerThread.Start();
            recordingThread = new Thread(ToggleRecording);
            recordingThread.Start();
        }

        // Get the headset microphone
        string[] devices = Microphone.devices;
        mic = devices[0];
    }
    private void Update()
    {
        if (!connectedToServer)
        {
            try
            {
                client = new TcpClient(serverIPAddress, port); // trying to connect to the server
                connectedToServer = true;
                if (connectedToServer)
                {
                    listenerThread = new Thread(ConnectClient);
                    listenerThread.Start();
                    recordingThread = new Thread(ToggleRecording);
                    recordingThread.Start();
                }
            }
            catch (Exception e)
            {
                Debug.LogError(e.Message);
                connectedToServer = false;
            }
        }
        if (Input.GetKeyDown(KeyCode.Space) || OVRInput.GetDown(OVRInput.RawButton.RHandTrigger))
        {
            StartRecording();
        }
        else if(Input.GetKeyUp(KeyCode.Space) || OVRInput.GetUp(OVRInput.RawButton.RHandTrigger))
        {
            StopRecording();
        }
    }

    private void ConnectClient() // You can directly use this
    {
        try
        {
            NetworkStream stream = client.GetStream();

            while (!applicationFinished)
            {
                byte[] buffer = new byte[10000000];
                int byteCount = stream.Read(buffer, 0, buffer.Length);
                byte[] dataTemp = new byte[byteCount];
                Buffer.BlockCopy(buffer, 0, dataTemp, 0, byteCount);
                dispatcher.Enqueue(() => HandleMessage(dataTemp));
            }
        }
        catch (Exception e)
        {
            dispatcher.Enqueue(() => Debug.LogError(e.Message));
        }

        Console.Read();
    }

    private void HandleMessage(byte[] outputData)
    {
        var STTCommandText = STTCommand.GetComponent<TextMeshProUGUI>();
        var LLMOutputText = LLMOutput.GetComponent<TextMeshProUGUI>();
        var output = System.Text.Encoding.ASCII.GetString(outputData);

        Debug.Log(output);


        if (output.Contains("STT:"))
        {
            STTCommandText.color = Color.white;
            STTCommandText.text = output;
        }
        else if (output.Contains("ONLY_SHOW_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("ONLY_SHOW_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Replace(";", "").Split(",");

            if (output.Replace(";", "").Split(",").Length < 2) { Debug.Log("No plants were sent"); return; }

            if (plants.Length == 0) { Debug.Log("0 PLANTS WERE SENT"); return; }
            List<string> plantsToShow = new List<string>();
            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                plantsToShow.Add(plant.Replace(" ", ""));

            }
            LLMOutputText.text += "Showing " + (plants.Length - 1).ToString() + " samples.";
            commandExecutor.Show(plantsToShow, "1");
        }
        else if (output.Contains("SHOW_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("SHOW_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Split(";");

            string t = "";

            commandExecutor.plantData.Clear();
            commandExecutor.valuesData.Clear();
            if (plants.Length == 0) { Debug.Log("0 PLANTS WERE SENT"); return; }
            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                string[] elements = plant.Split(",");
                if (elements.Length == 0) { break; }
                string plant_id = elements[0];
                string trait = elements[1];
                string plant_data = elements[2];
                Debug.Log(elements);

                if (trait != "bounding_box")
                {
                    float value = (float)Math.Round(Convert.ToDouble(plant_data), 2);
                    commandExecutor.plantData.Add(plant_id.Replace(" ", ""));
                    commandExecutor.valuesData.Add(value);
                    commandExecutor.trait = trait;
                }
                t = trait;
            }
            commandExecutor.displayData();
            LLMOutputText.text += "Showing " + t + " for " + (plants.Length - 1).ToString() + " samples.";
        }
        else if (output.Contains("DIST_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("DIST_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Split(";");

            commandExecutor.plantData.Clear();
            commandExecutor.valuesData.Clear();
            if (plants.Length == 0) { Debug.Log("0 PLANTS WERE SENT"); return; }

            string t = "";

            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                string[] elements = plant.Split(",");
                if (elements.Length < 3) { Debug.Log("0 ATTRS WERE SENT"); continue; }
                string plant_id = elements[0];
                string trait = elements[1];
                string plant_data = elements[2];

                if (trait != "bounding_box")
                {
                    float value = (float)Math.Round(Convert.ToDouble(plant_data), 2);
                    commandExecutor.plantData.Add(plant_id.Replace(" ", ""));
                    commandExecutor.valuesData.Add(value);
                    commandExecutor.trait = trait;
                }
            }

            commandExecutor.MakeGraphic("bar");
            LLMOutputText.text += "Showing " + t + " distribution for " + (plants.Length - 1).ToString() + " samples.";
        }
        else if (output.Contains("GROUPS_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("GROUPS_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] groups = output.Split(";");
            if (groups.Length == 0) { Debug.Log("0 GROUPS WERE SENT"); return; }

            string g = "";

            foreach (string group in groups)
            {
                string group_number = group.Split(":")[0].Replace("Group", "").Replace(" ", "");
                LLMOutputText.text = "Output: Added plants to group " + group_number;

                switch (group_number)
                {
                    case "1":
                        commandExecutor.group1.Clear();
                        break;
                    case "2":
                        commandExecutor.group2.Clear();
                        break;
                    case "3":
                        commandExecutor.group3.Clear();
                        break;
                    case "4":
                        commandExecutor.group4.Clear();
                        break;
                    case "5":
                        commandExecutor.group5.Clear();
                        break;
                    default:
                        break;
                }
                if (group.Split(":").Length != 2) { Debug.Log("No plants were sent"); return; }
                string[] plants = group.Split(":")[1].Split(",");
                if (plants.Length == 0) { Debug.Log("0 PLANTS WERE SENT"); return; }
                foreach (string plant in plants)
                {
                    switch (group_number)
                    {
                        case "1":
                            commandExecutor.group1.Add(plant.Replace(" ", ""));
                            break;
                        case "2":
                            commandExecutor.group2.Add(plant.Replace(" ", ""));
                            break;
                        case "3":
                            commandExecutor.group3.Add(plant.Replace(" ", ""));
                            break;
                        case "4":
                            commandExecutor.group4.Add(plant.Replace(" ", ""));
                            break;
                        case "5":
                            commandExecutor.group5.Add(plant.Replace(" ", ""));
                            break;
                        default:
                            break;
                    }
                }
                g = group_number;
            }
            LLMOutputText.text += "Added plants to group " + g;
        }
        else if (output.Contains("PERCENTILE_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("PERCENTILE_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Replace(";", "").Split(",");
            if (output.Replace(";", "").Split(",").Length < 2) { Debug.Log("No plants were sent"); return; }
            List<string> plantsToShow = new List<string>();
            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                plantsToShow.Add(plant.Replace(" ", ""));

            }
            LLMOutputText.text += "Selecting " + (plants.Length - 1).ToString() + " samples via percentile.";
            commandExecutor.ListPlants(plantsToShow, "Percentile");
        }
        else if (output.Contains("CONDITION_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("CONDITION_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Replace(";", "").Split(",");
            if (output.Replace(";", "").Split(",").Length < 2) { Debug.Log("No plants were sent"); return; }
            List<string> plantsToShow = new List<string>();
            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                plantsToShow.Add(plant.Replace(" ", ""));

            }
            LLMOutputText.text += "Selecting " + (plants.Length - 1).ToString() + " samples via condition.";

            commandExecutor.ListPlants(plantsToShow, "Condition");
        }
        else if (output.Contains("TOP_N_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("TOP_N_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] plants = output.Replace(";", "").Split(",");
            if (output.Replace(";", "").Split(",").Length < 2) { Debug.Log("No plants were sent"); return; }
            List<string> plantsToShow = new List<string>();
            foreach (string plant in plants)
            {
                if (plant == "") { break; }
                plantsToShow.Add(plant.Replace(" ", ""));

            }
            LLMOutputText.text += "Selecting " + (plants.Length - 1).ToString() + " samples via top.";

            commandExecutor.ListPlants(plantsToShow, "Top");
        }
        else if (output.Contains("COMPARE_MARKER"))
        {
            commandExecutor.clearGraphic();
            LLMOutputText.text = "Output: ";
            output = output.Replace("COMPARE_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            string[] groups = output.Split(";");

            string trait = groups[2];

            List<string> group_to_compare1 = new List<string>();
            List<float> group_to_compare_values1 = new List<float>();
            List<string> group_to_compare2 = new List<string>();
            List<float> group_to_compare_values2 = new List<float>();
            List<string> group_IDs = new List<string>();

            int i = 0;
            foreach (string group in groups)
            {

                if (!group.Contains(":")) { continue; }
                string groupID = group.Split(":")[0].Replace("Group", "");
                group_IDs.Add(groupID);

                string[] plants = group.Split(":")[1].Split(",");

                foreach (string plant in plants)
                {
                    if (plant == "") { continue; }
                    string plantID = plant.Split("-")[0];
                    float plantVal = (float)Math.Round(Convert.ToDouble(plant.Split("-")[1]), 2);

                    switch (i)
                    {
                        case 0:
                            group_to_compare1.Add(plantID);
                            group_to_compare_values1.Add(plantVal);
                            break;
                        case 1:
                            group_to_compare2.Add(plantID);
                            group_to_compare_values2.Add(plantVal);
                            break;
                        default:
                            break;
                    }
                }
                i += 1;
            }

            commandExecutor.CompareGroups(group_to_compare1, group_to_compare_values1, group_to_compare2, group_to_compare_values2, group_IDs, trait);
            LLMOutputText.text += "Comparing groups " + group_IDs[0] + " and " + group_IDs[1] + ".";

        }
        else if (output.Contains("CLARIFY_MARKER"))
        {
            output = output.Replace("CLARIFY_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");

            STTCommandText.text = "Output: " + output;
        }
        else if (output.Contains("CMD_END_MARKER"))
        {
            return;
        }
        else if (output.Contains("ERROR_MARKER"))
        {
            STTCommandText.text = output.Replace("ERROR_MARKER", "").Replace("FUNC_END_MARKER", "").Replace("CMD_END_MARKER", "");
        }
        else
        {
            STTCommandText.color = Color.red;
            STTCommandText.text = "I do not understand.";
        }
    }
    public void ClearSTTCommandText()
    {
        STTCommand.GetComponent<TextMeshProUGUI>().text = "";
        STTCommand.GetComponent<TextMeshProUGUI>().color = Color.white;
    }
    
    public void ClearLLMCommandText()
    {
        LLMOutput.GetComponent<TextMeshProUGUI>().text = "";
        LLMOutput.GetComponent<TextMeshProUGUI>().color = Color.white;
    }

    private void SendString(string message) // you can directly use this for sending string
    {
        uploadIndicator.SetActive(true);
        SendMessage(System.Text.Encoding.ASCII.GetBytes(message));  
    }

    private void SendMessage(byte[] message) // you can directly use this for sending byte[]
    {
        try
        {
            uploadIndicator.SetActive(true);
            client.GetStream().Write(message, 0, message.Length);
        }
        catch (Exception e)
        {
            Debug.Log(e + "\n");
        }
    }

    public void StartRecording()
    {
        startRecording = true;
    }

    public void StopRecording()
    {
        stopRecording = true;
    }

    private void ToggleRecording()
    {
        while (!applicationFinished)
        {
            if (startRecording)
            {
                dispatcher.Enqueue(() =>
                {
                    try
                    {
                        micOff.SetActive(false);
                        micOn.SetActive(true);

                        userAudio = Microphone.Start(mic, false, 20, 16000);
                        startOfClip = 0;
                    }
                    catch(Exception e)
                    {
                        Debug.LogError(e.Message);
                    }
                });
                startRecording = false;
            }

            if (stopRecording)
            {
                dispatcher.Enqueue(() =>
                {
                    if (Microphone.IsRecording(mic))
                    {
                        try
                        {
                            if (userAudio.length < 0.5f)
                            {
                                return;
                            }

                            micOn.SetActive(false);
                            micOff.SetActive(true);

                            endOfClip = Microphone.GetPosition(mic);
                            var actualRecordedSamples = endOfClip - startOfClip;
                            float[] data = new float[actualRecordedSamples];
                            userAudio.GetData(data, (int)startOfClip);

                            if (data.Length < 10)
                            {
                                return;
                            }

                            AudioClip voiceCommand = AudioClip.Create("VoiceCommand", (int)actualRecordedSamples, userAudio.channels,
                                userAudio.frequency, false);
                            voiceCommand.SetData(data, 0);

                            Microphone.End(mic);

                            string fName = "Command.wav";
                            SaveWav.Save(fName, voiceCommand);
                            var filepath = Path.Combine(Application.persistentDataPath, fName);
                            byte[] byteData = File.ReadAllBytes(filepath);

                            SendMessage(byteData);
                            SendString("EOF_MARKER");
                        }
                        catch (Exception e)
                        {
                            Debug.LogError(e.Message);
                        }
                    }
                    else
                    {
                        if (userAudio.length < 0.5f) return;
                        try
                        {
                            string fName = "Command.wav";
                            SaveWav.Save(fName, userAudio);
                            var filepath = Path.Combine(Application.persistentDataPath, fName);
                            byte[] byteData = File.ReadAllBytes(filepath);
                            SendMessage(byteData);
                            SendString("EOF_MARKER");
                        }
                        catch (Exception e)
                        {
                            Debug.LogError(e.Message);
                        }
                    }
                });
                stopRecording = false;
            }
            Thread.Sleep(100); // Helper pause to limit thread load
        }
    }

    public void OnApplicationQuit()
    {
        Debug.Log("onapplicationquit");
        applicationFinished = true;
        if (connectedToServer)
        {
            client.Close();
            listenerThread.Join();
            recordingThread.Join();
        }
    }
}
