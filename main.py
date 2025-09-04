import requests
import time
import json
import uuid
import random
import urllib.parse
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

URL = "https://api-gw-tg.memefi.club/graphql"

BASE_HEADERS = {
    "accept": "*/*",
    "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
    "content-type": "application/json",
    "origin": "https://tg-app.memefi.club",
    "priority": "u=1, i",
    "referer": "https://tg-app.memefi.club/",
    "sec-ch-ua-mobile": "?1",
    "sec-ch-ua-platform": '"Android"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "x-requested-with": "org.telegram.messenger"
}

ANDROID_VERSIONS = ["12", "13", "14"]
CHROME_VERSIONS = ["137", "138", "139"]
DEVICES = ["Samsung SM-G998B", "Samsung SM-M135FU", "Google Pixel 7", "OnePlus 9"]
SDK_VERSIONS = ["31", "32", "33", "34"]

LOGIN_QUERY = """
mutation MutationTelegramUserLogin($webAppData: TelegramWebAppDataInput!, $referralCode: String) {
  telegramUserLogin(webAppData: $webAppData, referralCode: $referralCode) {
    access_token
    __typename
  }
}
"""

BOOSTER_QUERY = """
mutation telegramGameActivateBooster($boosterType: BoosterType!) {
  telegramGameActivateBooster(boosterType: $boosterType) {
    _id
    coinsAmount
    seasonOneCoinsAmount
    currentEnergy
    maxEnergy
    weaponLevel
    zonesCount
    tapsReward
    energyLimitLevel
    energyRechargeLevel
    tapBotLevel
    currentBoss {
      level
      currentHealth
      maxHealth
      __typename
    }
    bossSeasonOne {
      level
      currentHealth
      maxHealth
      __typename
    }
    freeBoosts {
      _id
      currentTurboAmount
      maxTurboAmount
      turboLastActivatedAt
      turboAmountLastRechargeDate
      currentRefillEnergyAmount
      maxRefillEnergyAmount
      refillEnergyLastActivatedAt
      refillEnergyAmountLastRechargeDate
      __typename
    }
    bonusLeaderDamageEndAt
    bonusLeaderDamageStartAt
    bonusLeaderDamageMultiplier
    nonce
    spinEnergyNextRechargeAt
    spinEnergyNonRefillable
    spinEnergyRefillable
    spinEnergyTotal
    spinEnergyStaticLimit
    __typename
  }
}
"""

TAPS_QUERY = """
mutation MutationGameProcessTapsBatch($payload: TelegramGameTapsBatchInput!) {
  telegramGameProcessTapsBatch(payload: $payload) {
    _id
    coinsAmount
    seasonOneCoinsAmount
    currentEnergy
    maxEnergy
    weaponLevel
    zonesCount
    tapsReward
    energyLimitLevel
    energyRechargeLevel
    tapBotLevel
    currentBoss {
      level
      currentHealth
      maxHealth
      __typename
    }
    bossSeasonOne {
      level
      currentHealth
      maxHealth
      __typename
    }
    freeBoosts {
      _id
      currentTurboAmount
      maxTurboAmount
      turboLastActivatedAt
      turboAmountLastRechargeDate
      currentRefillEnergyAmount
      maxRefillEnergyAmount
      refillEnergyLastActivatedAt
      refillEnergyAmountLastRechargeDate
      __typename
    }
    bonusLeaderDamageEndAt
    bonusLeaderDamageStartAt
    bonusLeaderDamageMultiplier
    nonce
    spinEnergyNextRechargeAt
    spinEnergyNonRefillable
    spinEnergyRefillable
    spinEnergyTotal
    spinEnergyStaticLimit
    __typename
  }
}
"""

UPGRADE_QUERY = """
mutation telegramGamePurchaseUpgrade($upgradeType: UpgradeType!) {
  telegramGamePurchaseUpgrade(type: $upgradeType) {
    _id
    coinsAmount
    seasonOneCoinsAmount
    currentEnergy
    maxEnergy
    weaponLevel
    zonesCount
    tapsReward
    energyLimitLevel
    energyRechargeLevel
    tapBotLevel
    currentBoss {
      level
      currentHealth
      maxHealth
      __typename
    }
    bossSeasonOne {
      level
      currentHealth
      maxHealth
      __typename
    }
    freeBoosts {
      _id
      currentTurboAmount
      maxTurboAmount
      turboLastActivatedAt
      turboAmountLastRechargeDate
      currentRefillEnergyAmount
      maxRefillEnergyAmount
      refillEnergyLastActivatedAt
      refillEnergyAmountLastRechargeDate
      __typename
    }
    bonusLeaderDamageEndAt
    bonusLeaderDamageStartAt
    bonusLeaderDamageMultiplier
    nonce
    spinEnergyNextRechargeAt
    spinEnergyNonRefillable
    spinEnergyRefillable
    spinEnergyTotal
    spinEnergyStaticLimit
    __typename
  }
}
"""

console = Console()

def generate_nonce():
    return str(uuid.uuid4()).replace("-", "")

def generate_user_agent():
    android_version = random.choice(ANDROID_VERSIONS)
    chrome_version = random.choice(CHROME_VERSIONS)
    device = random.choice(DEVICES)
    sdk_version = random.choice(SDK_VERSIONS)
    return f"Mozilla/5.0 (Linux; Android {android_version}; {device}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version}.0.0.0 Mobile Safari/537.36 Telegram-Android/11.14.1 (Android {android_version}; SDK {sdk_version}; LOW)"

def parse_init_data(init_data_url):
    try:
        parsed_url = urllib.parse.urlparse(init_data_url)
        if not parsed_url.fragment:
            raise ValueError("No fragment found in the init data URL")
        query_params = urllib.parse.parse_qs(parsed_url.fragment)
        if "tgWebAppData" not in query_params:
            raise ValueError("tgWebAppData not found in the URL fragment")
        
        tg_web_app_data = query_params["tgWebAppData"][0]
        params = urllib.parse.parse_qs(tg_web_app_data)
        
        if not all(key in params for key in ["query_id", "user", "auth_date", "signature", "hash"]):
            raise ValueError("Missing required parameters in tgWebAppData")
        
        user_str = urllib.parse.unquote(params["user"][0])
        try:
            user_json = json.loads(user_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse user JSON: {e}")
        
        user_filtered = {
            "id": user_json.get("id"),
            "first_name": user_json.get("first_name"),
            "last_name": user_json.get("last_name"),
            "username": user_json.get("username"),
            "language_code": user_json.get("language_code"),
            "allows_write_to_pm": user_json.get("allows_write_to_pm")
        }
        
        web_app_data = {
            "auth_date": int(params["auth_date"][0]),
            "hash": params["hash"][0],
            "query_id": params["query_id"][0],
            "checkDataString": f"auth_date={params['auth_date'][0]}\nquery_id={params['query_id'][0]}\nsignature={params['signature'][0]}\nuser={params['user'][0]}",
            "user": user_filtered
        }
        return web_app_data
    except Exception as e:
        console.print(f"[bold red]❌ Error parsing init data: {e}[/bold red]")
        return None

def login_user(init_data_url):
    web_app_data = parse_init_data(init_data_url)
    if not web_app_data:
        return None
    payload = [{
        "operationName": "MutationTelegramUserLogin",
        "variables": {"webAppData": web_app_data},
        "query": LOGIN_QUERY
    }]
    headers = BASE_HEADERS.copy()
    headers["user-agent"] = generate_user_agent()
    headers["x-cool"] = str(uuid.uuid4())
    console.print("[bold blue]🔑 Attempting login...[/bold blue]")
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description="Logging in", total=None)
        try:
            response = requests.post(URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            if "errors" in data[0]:
                for error in data[0]["errors"]:
                    console.print(f"[bold red]❌ Login error: {error['message']}[/bold red]")
                return None
            console.print("[bold green]✅ Login successful![/bold green]")
            return data[0]["data"]["telegramUserLogin"]["access_token"]
        except requests.RequestException as e:
            console.print(f"[bold red]❌ Error during login: {e}[/bold red]")
            return None
        finally:
            time.sleep(3)

def activate_booster(booster_type, headers):
    payload = [{
        "operationName": "telegramGameActivateBooster",
        "variables": {"boosterType": booster_type},
        "query": BOOSTER_QUERY
    }]
    console.print(f"[bold blue]🚀 Attempting to activate {booster_type} booster...[/bold blue]")
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description=f"Activating {booster_type}", total=None)
        try:
            response = requests.post(URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            if "errors" in data[0]:
                for error in data[0]["errors"]:
                    if error["message"] == f"{booster_type} is not available now":
                        console.print(f"[bold yellow]⚠ {booster_type} is not available now.[/bold yellow]")
                        return None
                    console.print(f"[bold red]❌ {booster_type} error: {error['message']}[/bold red]")
                return None
            console.print(f"[bold green]✅ {booster_type} activated successfully![/bold green]")
            return data[0]["data"]["telegramGameActivateBooster"]
        except requests.RequestException as e:
            console.print(f"[bold red]❌ Error activating {booster_type}: {e}[/bold red]")
            return None
        finally:
            time.sleep(3)

def purchase_upgrade(upgrade_type, headers):
    payload = [{
        "operationName": "telegramGamePurchaseUpgrade",
        "variables": {"upgradeType": upgrade_type},
        "query": UPGRADE_QUERY
    }]
    console.print(f"[bold blue]🛠 Attempting to purchase {upgrade_type} upgrade...[/bold blue]")
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description=f"Purchasing {upgrade_type}", total=None)
        try:
            response = requests.post(URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            if "errors" in data[0]:
                for error in data[0]["errors"]:
                    console.print(f"[bold red]❌ {upgrade_type} upgrade error: {error['message']}[/bold red]")
                    if "insufficient" in error["message"].lower():
                        console.print(f"[bold yellow]⚠ Insufficient coins for {upgrade_type} upgrade.[/bold yellow]")
                    elif "not available" in error["message"].lower():
                        console.print(f"[bold yellow]⚠ {upgrade_type} upgrade not available.[/bold yellow]")
                return None
            console.print(f"[bold green]✅ {upgrade_type} upgrade purchased successfully![/bold green]")
            return data[0]["data"]["telegramGamePurchaseUpgrade"]
        except requests.RequestException as e:
            console.print(f"[bold red]❌ Error purchasing {upgrade_type} upgrade: {e}[/bold red]")
            return None
        finally:
            time.sleep(3)

def send_taps(current_energy, nonce, headers, max_retries=3):
    taps_count = current_energy
    vector = ",".join(["3"] * taps_count)
    payload = [{
        "operationName": "MutationGameProcessTapsBatch",
        "variables": {
            "payload": {
                "nonce": nonce,
                "tapsCount": taps_count,
                "vector": vector
            }
        },
        "query": TAPS_QUERY
    }]
    for attempt in range(max_retries):
        console.print(f"[bold blue]👆 Sending tap {attempt + 1}/{max_retries} with energy: {current_energy}[/bold blue]")
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            progress.add_task(description="Sending tap", total=None)
            try:
                response = requests.post(URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                if "errors" in data[0] and any(error["message"] == "Rate limited" for error in data[0]["errors"]):
                    wait_time = random.uniform(60, 300)
                    console.print(f"[bold yellow]⚠ Rate limit hit, retrying in {wait_time:.2f} seconds (attempt {attempt + 1}/{max_retries})[/bold yellow]")
                    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
                        progress.add_task(description=f"Waiting {wait_time:.2f} seconds", total=None)
                        time.sleep(wait_time)
                    continue
                if data[0]["data"] is None:
                    console.print("[bold red]❌ No data in response, stopping tap attempt.[/bold red]")
                    return None
                return data[0]["data"]["telegramGameProcessTapsBatch"]
            except requests.RequestException as e:
                console.print(f"[bold red]❌ Error sending taps: {e}[/bold red]")
                if attempt < max_retries - 1:
                    wait_time = random.uniform(60, 300)
                    console.print(f"[bold yellow]⚠ Retrying in {wait_time:.2f} seconds (attempt {attempt + 1}/{max_retries})[/bold yellow]")
                    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
                        progress.add_task(description=f"Waiting {wait_time:.2f} seconds", total=None)
                        time.sleep(wait_time)
                else:
                    console.print("[bold red]❌ Max retries reached, stopping tap attempt.[/bold red]")
                    return None
            finally:
                time.sleep(3)
    return None

def display_tap_summary(tap_number, coins, energy, boss_health):
    table = Table(title=f"Tap {tap_number} Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    table.add_row("Coins", str(coins))
    table.add_row("Energy", str(energy))
    table.add_row("Boss Health", str(boss_health))
    console.print(table)

def main():
    console.print(Panel.fit("[bold cyan]🎮 MemeFi Turbo Taps Bot by t.me/whywetap [/bold cyan]", border_style="blue"))
    init_data_url = input("Please enter the Telegram WebApp init data URL: ")
    access_token = login_user(init_data_url)
    if not access_token:
        console.print("[bold red]❌ Failed to obtain access token. Exiting.[/bold red]")
        return
    
    headers = BASE_HEADERS.copy()
    headers["authorization"] = f"Bearer {access_token}"
    headers["user-agent"] = generate_user_agent()
    headers["x-cool"] = str(uuid.uuid4())
    
    initial_response = {
        "freeBoosts": {
            "currentTurboAmount": 3,
            "maxTurboAmount": 3,
            "currentRefillEnergyAmount": 3,
            "maxRefillEnergyAmount": 3
        },
        "currentEnergy": 170,
        "nonce": "0efba4ac11209cce88edb5ce7d825e44c37f0ace29369e7033b6085048c40cec"
    }
    
    last_energy_cap_time = 0
    last_damage_time = 0
    UPGRADE_INTERVAL = 100
    
    while True:
        current_time = time.time()
        
        if current_time - last_energy_cap_time >= UPGRADE_INTERVAL:
            headers["user-agent"] = generate_user_agent()
            headers["x-cool"] = str(uuid.uuid4())
            upgrade_response = purchase_upgrade("EnergyCap", headers)
            if upgrade_response:
                initial_response["currentEnergy"] = upgrade_response["currentEnergy"]
                initial_response["nonce"] = upgrade_response["nonce"]
                initial_response["freeBoosts"] = upgrade_response["freeBoosts"]
            last_energy_cap_time = current_time
        
        if current_time - last_damage_time >= UPGRADE_INTERVAL:
            headers["user-agent"] = generate_user_agent()
            headers["x-cool"] = str(uuid.uuid4())
            upgrade_response = purchase_upgrade("Damage", headers)
            if upgrade_response:
                initial_response["currentEnergy"] = upgrade_response["currentEnergy"]
                initial_response["nonce"] = upgrade_response["nonce"]
                initial_response["freeBoosts"] = upgrade_response["freeBoosts"]
            last_damage_time = current_time
        
        current_energy = initial_response["currentEnergy"]
        nonce = initial_response["nonce"]
        if initial_response["freeBoosts"]["currentRefillEnergyAmount"] > 0:
            headers["user-agent"] = generate_user_agent()
            headers["x-cool"] = str(uuid.uuid4())
            recharge_response = activate_booster("Recharge", headers)
            if recharge_response:
                current_energy = recharge_response["currentEnergy"]
                nonce = recharge_response["nonce"]
                initial_response["freeBoosts"] = recharge_response["freeBoosts"]
            else:
                console.print("[bold yellow]⚠ Recharge activation failed or unavailable, proceeding with current energy.[/bold yellow]")
        
        turbo_active = False
        if initial_response["freeBoosts"]["currentTurboAmount"] > 0:
            headers["user-agent"] = generate_user_agent()
            headers["x-cool"] = str(uuid.uuid4())
            turbo_response = activate_booster("Turbo", headers)
            if turbo_response:
                turbo_active = True
                current_energy = turbo_response["currentEnergy"]
                nonce = turbo_response["nonce"]
                initial_response["freeBoosts"] = turbo_response["freeBoosts"]
            else:
                console.print("[bold yellow]⚠ Turbo activation failed or unavailable, proceeding with normal taps.[/bold yellow]")
        
        start_time = time.time()
        taps_sent = 0
        
        while time.time() - start_time < 10 and taps_sent < 10:
            if current_energy <= 0:
                console.print("[bold yellow]⚠ No energy left for taps.[/bold yellow]")
                break
            headers["user-agent"] = generate_user_agent()
            headers["x-cool"] = str(uuid.uuid4())
            response = send_taps(current_energy, nonce, headers)
            if response:
                current_energy = response["currentEnergy"]
                nonce = response["nonce"]
                initial_response["freeBoosts"] = response["freeBoosts"]
                display_tap_summary(taps_sent + 1, response["coinsAmount"], current_energy, response["currentBoss"]["currentHealth"])
            else:
                console.print("[bold red]❌ Failed to send taps.[/bold red]")
                break
            taps_sent += 1
        
        console.print("[bold cyan]⏳ Duration ended or 10 taps sent.[/bold cyan]")
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            progress.add_task(description="Waiting for next cycle", total=None)
            time.sleep(20)

if __name__ == "__main__":
    main()
