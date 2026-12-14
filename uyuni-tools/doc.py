resp = self.call("system/getId", payload={"name": hostname}, http_method="GET")
if resp.get("success"):
    for item in resp.get("result"):
        all_sid.append(int(item["id"]))
else:
    raise MLMAPIError("Could not extract system IDs from getId response: %r" % (resp,))


    def schedule_listcompletedsystems(self, action_id):
        resp = self.call("schedule/listInCompletedSystems",
                         payload={"actionId": action_id}, http_method="GET")
        if resp.get("success"):
            return resp.get("result")
        raise MLMAPIError(f"Unable to get events in completes for id {action_id}. ")

    def schedule_listfailedsystems(self, action_id):
        resp = self.call("schedule/listInFailedSystems",
                         payload={"actionId": action_id}, http_method="GET")
        if resp.get("success"):
            return resp.get("result")
        raise MLMAPIError(f"Unable to get events in failed for id {action_id}. ")

    def contentmanagement_listprojectenvironment(self, project, no_fatal=False):
        resp = self.call("contentmanagement/listProjectEnvironment",
                         payload={"projectLabel": project}, http_method="GET")
        if resp.get("success"):
            return resp.get("result")
        if no_fatal:
            return []
        else:
            raise MLMAPIError(f"Unable to get events in completes for id {action_id}. ")


