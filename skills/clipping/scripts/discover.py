"""Discover Twitch streams and recent clips, metadata only. Requires Twitch app/user token."""
import os, json, urllib.request, urllib.parse, datetime

def get(path, **params):
    url = "https://api.twitch.tv/helix/" + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Client-Id":os.environ["TWITCH_CLIENT_ID"],"Authorization":"Bearer "+os.environ["TWITCH_ACCESS_TOKEN"]})
    with urllib.request.urlopen(req,timeout=30) as response:
        return json.load(response)["data"]

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    since = now - datetime.timedelta(days=2)
    streams = get("streams",first=20)
    results=[]
    for s in streams:
        clips=get("clips",broadcaster_id=s["user_id"],first=5,started_at=since.isoformat(),ended_at=now.isoformat())
        results.append({"stream":s,"clips":clips})
    print(json.dumps({"observed_at":now.isoformat(),"results":results},indent=2))
if __name__=="__main__":
    main()
