using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using Unity.VisualScripting;
using UnityEngine;
using XCharts.Runtime;
using TMPro;
using System;
public class CommandExecutor : MonoBehaviour
{
    [SerializeField]
    private List<GameObject> charts;

    [SerializeField]
    private GameObject chart1;

    [SerializeField]
    private GameObject chart2;

    [SerializeField]
    private GameObject canvas;

    [SerializeField]
    private GameObject emptyGraph;

    [SerializeField]
    private GameObject field;

    [SerializeField]
    private GameObject field2;

    [SerializeField]
    private GameObject ground;

    [SerializeField]
    private GameObject sortedZone;
    
    [SerializeField]
    private GameObject cam;

    public List<string> plantData = new List<string>();
    public List<string> group1 = new List<string>();
    public List<string> group2 = new List<string>();
    public List<string> group3 = new List<string>();
    public List<string> group4 = new List<string>();
    public List<string> group5 = new List<string>();
    public List<float> valuesData = new List<float>();
    public string trait = "";

    public bool test = false;
    private Stack<List<List<string>>> stateStack = new Stack<List<List<string>>>();
    private Stack<List<float>> dataStk = new Stack<List<float>>();

    private void Start()
    {
        SaveState();
    }

    public string ExecIntendedAction(string intendedAction)
    {
        string resultMsg; 
        resultMsg = "This method is not implemented.";
        return resultMsg;
    }
    public void displayData()
    {
        int i = 0;
        foreach (string plant in plantData)
        {
            float val = valuesData[i];

            foreach (Transform child in field.transform)
            {
                GameObject p = child.gameObject;

                if (p.name.Replace("2022_06_08_", "") == plant && p.activeSelf)
                {
                    //Activate canvas
                    p.transform.GetChild(0).gameObject.SetActive(true);
                    //Set canvas to value
                    p.transform.GetChild(0).GetChild(0).GetComponent<TextMeshProUGUI>().text = p.name.Replace("2022_06_08_", "") + "\n" + Math.Round(val, 2).ToString();
                    p.transform.GetChild(0).GetChild(0).GetComponent<TextMeshProUGUI>().fontSize = 24;
                }
            }
            i += 1;
        }
    }
    public void clearGraphic()
    {
        foreach (Transform child in chart1.transform)
        {
            Destroy(child.gameObject);
        }
        foreach (Transform child in chart2.transform)
        {
            Destroy(child.gameObject);
        }
        //Look for plant ID
        foreach (Transform child in sortedZone.transform)
        {
            Destroy(child.gameObject);
        }

        foreach (Transform child in field.transform)
        {
            GameObject p = child.gameObject;
            p.transform.GetChild(0).GetChild(0).GetComponent<TextMeshProUGUI>().text = p.name.Replace("2022_06_08_", "");
            p.transform.GetChild(0).GetChild(0).GetComponent<TextMeshProUGUI>().fontSize = 36;
        }

        field.transform.rotation = Quaternion.Euler(0f, 0f, 0f);
        field.SetActive(true);
        field2.SetActive(false);
    }
    public void MakeGraphic(string type) {
        GameObject graph2spawn = emptyGraph;
        foreach (GameObject chart in charts)
        {
            if (chart.name.ToLower().Contains(type.ToLower())) {
                graph2spawn = chart;
            }
        }
        if (graph2spawn.name.ToLower().Contains(emptyGraph.name.ToLower())) { return; }

        GameObject graphic = Instantiate(graph2spawn);

        foreach (Transform child in chart1.transform) { Destroy(child.gameObject); }
        foreach (Transform child in chart2.transform) { Destroy(child.gameObject); }

        graphic.transform.SetParent(chart1.transform);
        graphic.transform.localPosition = Vector3.zero;
        graphic.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
        graphic.transform.localScale = new Vector3(3.0f, 3.0f, 3.0f);
        int n = plantData.Count;

        // get script and set values
        switch (graph2spawn.name)
        {
            case "BarChart":
                for (int i = 0; i < n; i++)
                {
                    graphic.GetComponent<BarChart>().AddData(0, Math.Round(valuesData[i], 2), plantData[i]);
                    graphic.GetComponent<BarChart>().AddXAxisData(plantData[i], 0);
                    graphic.GetComponent<BarChart>().EnsureChartComponent<Title>().text = trait;
                    graphic.GetComponent<BarChart>().EnsureChartComponent<XAxis>().splitNumber = n;
                }
                break;
            case "LineChart":
                for (int i = 0; i < n; i++)
                {
                    graphic.GetComponent<LineChart>().AddData(0, Math.Round(valuesData[i], 2), plantData[i]);
                    graphic.GetComponent<LineChart>().AddXAxisData(plantData[i], 0);
                    graphic.GetComponent<LineChart>().EnsureChartComponent<Title>().text = trait;
                    graphic.GetComponent<BarChart>().EnsureChartComponent<XAxis>().splitNumber = n;
                }
                break;
            default:
                break;
        }
    }

    public void Show(List<string> plants, string field_to_use)
    {
        if (field_to_use == "1")
        {
            foreach (Transform child in field.transform)
            {
                GameObject p = child.gameObject;
                p.SetActive(false);
            }
            //Look for plant ID
            foreach (string plant in plants)
            {
                //Deactivate all other plants 
                foreach (Transform child in field.transform)
                {
                    GameObject p = child.gameObject;

                    if (p.name.Replace("2022_06_08_", "") == plant)
                    {
                        Debug.Log(p.name);
                        Debug.Log(plant);
                        p.SetActive(true);
                    }

                }
            }
        }
        else
        {
            field2.SetActive(true);
            foreach (Transform child in field2.transform)
            {
                GameObject p = child.gameObject;
                p.SetActive(false);
            }
            //Look for plant ID
            foreach (string plant in plants)
            {
                //Deactivate all other plants 
                foreach (Transform child in field2.transform)
                {
                    GameObject p = child.gameObject;

                    if (p.name.Replace("2022_06_08_", "") == plant)
                    {
                        Debug.Log(p.name);
                        Debug.Log(plant);
                        p.SetActive(true);
                    }

                }
            }
        }
    }

    public void ListPlants(List<string> plants, string ListType)
    {
        switch (ListType)
        {
            case "Percentile":
                Show(plants, "1");
                break;
            case "Condition":
                Show(plants, "1");
                break;
            case "Top":
                Show(plants, "1");
                break;
            default:
                break;
        }
    }
    
    public void clearField()
    {
        field.SetActive(true);
        field2.SetActive(false);
        ground.SetActive(true);
    }

    public void CompareGroups(List<string> g1_IDs, List<float> g1_Val, List<string> g2_IDs, List<float> g2_Val, List<string> gIDs, string trait)
    {
        GameObject graphic1 = Instantiate(charts[0]);
        GameObject graphic2 = Instantiate(charts[0]);

        foreach (Transform child in chart1.transform) { Destroy(child.gameObject); }
        foreach (Transform child in chart2.transform) { Destroy(child.gameObject); }

        graphic1.transform.SetParent(chart1.transform);
        graphic1.transform.localPosition = Vector3.zero;
        graphic1.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
        graphic1.transform.localScale = new Vector3(3.0f, 3.0f, 3.0f);
        int n1 = g1_Val.Count;

        graphic2.transform.SetParent(chart2.transform);
        graphic2.transform.localPosition = Vector3.zero;
        graphic2.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
        graphic2.transform.localScale = new Vector3(3.0f, 3.0f, 3.0f);
        int n2 = g2_Val.Count;

        // get script and set values
        for (int i = 0; i < n1; i++)
        {
            graphic1.GetComponent<BarChart>().AddData(0, Math.Round(g1_Val[i], 2), g1_IDs[i]);
            graphic1.GetComponent<BarChart>().AddXAxisData(g1_IDs[i], 0);
            graphic1.GetComponent<BarChart>().EnsureChartComponent<Title>().text = "Group " + gIDs[0] + " (forward field) - " +  trait;
        }
        graphic1.GetComponent<BarChart>().EnsureChartComponent<XAxis>().splitNumber = n1;

        // get script and set values
        for (int i = 0; i < n2; i++)
        {
            graphic2.GetComponent<BarChart>().AddData(0, Math.Round(g2_Val[i], 2), g2_IDs[i]);
            graphic2.GetComponent<BarChart>().AddXAxisData(g2_IDs[i], 0);
            graphic2.GetComponent<BarChart>().EnsureChartComponent<Title>().text = "Group " + gIDs[1] + " (backward field) - " + trait;
        }
        graphic2.GetComponent<BarChart>().EnsureChartComponent<XAxis>().splitNumber = n2;
        Show(g1_IDs, "1");
        Show(g2_IDs, "2");
    }
}
