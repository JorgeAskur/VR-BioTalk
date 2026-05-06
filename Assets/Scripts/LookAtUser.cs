using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class LookAtUser : MonoBehaviour
{   
    private GameObject user;

    private void Start()
    {
        user = GameObject.Find("OVRPlayerController");
    }

    // Update is called once per frame
    void Update()
    {
        transform.LookAt(user.transform);
        transform.Rotate(new Vector3(0f, 180f, 0f));
    }
}
