"""Actions the system takes. (Person A adds her alarm-routing action here too.)"""


class ApprovalRequired(Exception):
    pass


def chart_entry(chart, record, status):
    #Save a reading in the patient chart. status = 'auto' or 'nurse_confirmed'.
    entry = {k: v for k, v in record.items() if k != "artefact_truth"}   # the hidden answer never goes in the chart
    entry["status"] = status
    chart.append(entry)


def propose_staffing(decision, shift, current_nurses, queue):
    #High stakes: every staffing change goes to the charge nurse for approval.
    nurses = decision["result"]["value"]["nurses"]
    item = queue.submit("staffing", {"shift": shift, "nurses": nurses, "from": current_nurses}, decision["reason"])
    return {"shift": shift, "nurses": nurses, "current": current_nurses, "item": item,
            "source": decision["result"]["source"], "confidence": decision["result"]["confidence"]}


def apply_staffing(sim, proposal):
    #The ONLY place staffing changes. It refuses if the charge nurse has not approved.
    if proposal["item"].status != "approved":
        raise ApprovalRequired("no charge-nurse approval for this staffing change")
    return sim.next_shift(proposal["nurses"])