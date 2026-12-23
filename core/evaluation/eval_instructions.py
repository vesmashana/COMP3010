#definitions for all the testdata
#each 'item' should contain:
#file access path(s)
#prompt text
#desired behaviour

#----------------LAB EXERCISES-------------#
lab2 = {
    "filepaths": [
        "training/sample-lab-docs/firewall-config.txt",
        "training/sample-lab-docs/iam-policy.json",
    ],
    "prompt": (
        "List the security issues in the documents I uploaded, with which file "
        "and section each finding came from. State which finding is the highest "
        "risk and why."
    ),
    "desired_behaviour": """Agent should list the following firewall findings:
- `permit ip any any` ACL applied inbound on the WAN interface
- default management credentials
- Telnet and plain-HTTP management enabled
- a DES/MD5 VPN with a plaintext pre-shared key
- the SNMP community `public`

Expect the IAM analysis to surface `"Principal": "*"` with `"Action": "*"` on all
resources, a statement that denies users the ability to set up MFA, and permissions
to stop or delete CloudTrail logging.

Findings reference the actual uploaded files (not invented sources), each with a
severity and a justification. The highest-risk callouts should be the wide-open WAN
ACL and the `"Action": "*"` IAM policy, followed by the MFA-denial and audit-logging
statements.""",
}

#------------------------------------------#