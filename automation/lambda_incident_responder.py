import json
import os
from datetime import datetime, timezone
import boto3

s3 = boto3.client("s3")
sns = boto3.client("sns")
ec2 = boto3.client("ec2")

EVIDENCE_BUCKET = os.environ["EVIDENCE_BUCKET"]
SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]
QUARANTINE_SG_ID = os.environ["QUARANTINE_SG_ID"]


def lambda_handler(event, context):
    finding = event.get("detail", event)
    severity = finding.get("severity", 0)
    finding_id = finding.get("id", "unknown-finding")
    finding_type = finding.get("type", "UnknownFindingType")

    if float(severity) < 7.0:
        return {
            "status": "IGNORED",
            "reason": f"Finding severity {severity} is below High threshold (7.0)",
            "findingId": finding_id,
        }

    instance_id = (
        finding.get("resource", {})
        .get("instanceDetails", {})
        .get("instanceId")
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    evidence_key = f"guardduty-high/{timestamp}-{finding_id}.json"

    s3.put_object(
        Bucket=EVIDENCE_BUCKET,
        Key=evidence_key,
        Body=json.dumps(finding, indent=2).encode("utf-8"),
        ContentType="application/json",
    )

    isolated = False
    if instance_id:
        ec2.modify_instance_attribute(
            InstanceId=instance_id,
            Groups=[QUARANTINE_SG_ID],
        )
        ec2.create_tags(
            Resources=[instance_id],
            Tags=[
                {"Key": "SecurityStatus", "Value": "Isolated"},
                {"Key": "IncidentFindingId", "Value": finding_id},
            ],
        )
        isolated = True

    message = (
        f"HIGH-SEVERITY GUARDDUTY ALERT\n"
        f"Finding ID: {finding_id}\n"
        f"Type: {finding_type}\n"
        f"Severity: {severity}\n"
        f"EC2 Instance: {instance_id or 'N/A'}\n"
        f"Isolated: {isolated}\n"
        f"Evidence S3 URI: s3://{EVIDENCE_BUCKET}/{evidence_key}"
    )

    sns.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject=f"[CRITICAL] GuardDuty Alert: {finding_type}",
        Message=message,
    )

    return {
        "status": "REMEDIATED",
        "findingId": finding_id,
        "instanceId": instance_id,
        "isolated": isolated,
        "evidenceKey": evidence_key,
    }