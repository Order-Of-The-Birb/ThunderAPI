# ThunderAPI  
ThunderAPI is an API that interfaces with Gaijin's backend used by War Thunder, [warthunder.com](https://warthunder.com/), and the [Gaijin marketplace](https://trade.gaijin.net/).  
It handles the authentication and token refreshing automatically, so the user only has to worry about a single ThunderAPI token.  
> [!IMPORTANT]  
> The service cleans up login records after 24 hours without authenticated activity. Use the token at least once per day to keep the record active.
> This can be done by calling any endpoint requiring authentication, or by using the dedicated `/v1/refresh-token` endpoint.  
> Refreshing is handled internally, so your existing ThunderAPI token remains valid afterward.  

The API also handles the conversion from Gaijin's compressed binary `BLK` format into usable JSON.  

> [!WARNING]  
> ThunderAPI is an unofficial project and is not affiliated with or endorsed by Gaijin Entertainment.  

## About  
This project is meant to be a spiritual successor to [Thunderinsights](https://github.com/djandDK/thunderinsights).  
After it was completely shut down around May 2026, I decided to continue this API and make it something even better.  
The Thunderinsights source code was used as a reference for some endpoints in the beginning. However, the majority of the endpoint logic was reverse-engineered using [HTTP Toolkit](https://httptoolkit.com/), Firefox DevTools, and my custom scripts (found in the [dev_tools](/dev_tools/) directory) that converted the raw hex to readable JSON.  

This API uses a different design philosophy from `Thunderinsights`: each user authenticates using their own Gaijin account. This allows the API to support functionality that the original project could not, including squadron management, marketplace access, and replay searching.  

Automatically generated API documentation is available at `/` (by default, `http://127.0.0.1:8001/`).  

## Authentication  
A lot of the endpoints outside of the `Authentication` category require an `Authorization: Bearer` header to be sent alongside the request, using a valid token obtained from `/v1/login`.  
Example:  
```bash  
curl -X GET \  
	'http://127.0.0.1:8001/v1/clans/logs/1061551' \  
	-H 'accept: application/json' \  
	-H 'Authorization: Bearer YOUR_THUNDERAPI_TOKEN'  
```  
### Limitations  
Currently, two-step authentication has only been tested using Gaijin Pass.  
If you use other forms of 2FA, logging in might not work properly.  

## Hosting  
Feel free to host this for yourself, if you feel up to the task. Otherwise the API can also be used through `thunderapi.mahoyoshino.hu` (please cache your results, instead of hammering the server).  
Setup instructions can be found in the [Self-hosting](#self-hosting) section.  

## Features  
- Squadron management  
- Marketplace access  
- Replay searching and parsing *(Searching in development)*  
- Player lookup  
- Squadron lookup  
- News and changelogs feed  
- Vehicle lookup *(in development)*  

## Privacy Policy

> [!IMPORTANT]
> When you sign in, the ThunderAPI instance receives your Gaijin email, password and any verification code. It also handles your session and refresh tokens. Only sign in through an operator you trust.

> [!WARNING]
> Anyone can modify ThunderAPI and run their own instance. A third-party server may run different code from this repository. [Self-host ThunderAPI](#self-hosting) if you want to keep your credentials under your own control.

See the [privacy policy](PRIVACY.md) for what an instance stores, how to make a data request, and how operators can export or erase a login record.

## Self-hosting  
### Prerequisites  
- `wt_ext_cli` binary (put in the [tools](/tools/) folder)  
- `binBlk` binary (put in the [tools](/tools/) folder)  
- Docker  
### Setup  
1. Clone the repo  
```bash  
git clone https://github.com/Order-Of-The-Birb/ThunderAPI.git  
```  
2. Move into the repository directory  
```bash  
cd ./ThunderAPI  
```  
3. Make a `.env`  
```bash  
cp ./.example.env ./.env  
```  
4. Edit the `.env` to fit your needs  
5. Build the Docker image  
```bash  
docker compose build  
```  
6. Run the Docker image  
```bash  
docker compose up -d  
```  

If you set `SERVER_EMAIL` and `SERVER_PASS`, you can approve Gaijin Pass requests on your device while the server runs in the background. If the server account uses an email code, start the service with an interactive terminal and enter the code within 15 minutes.

## Contributions  
Contributions are welcome.  
Pull requests that improve ThunderAPI without breaking existing functionality are encouraged  

## License  

ThunderAPI is licensed under the Apache License 2.0.  
See the [LICENSE](LICENSE) file for details.  
