import subprocess
from agentapps import Agent, Tool
from agentapps.model import GrokChat

# =====================================================
# 1️⃣ MODEL
# =====================================================

grok_model = GrokChat(
    id="grok-3-mini",
    api_key=""
)

# =====================================================
# 2️⃣ TOOLS (NO AI LOGIC)
# =====================================================

class CheckInstalledPatchesTool(Tool):
    def __init__(self):
        super().__init__(
            name="check_installed_patches",
            description="Retrieve installed Windows patches (HotFixes)"
        )

    def execute(self) -> str:
        try:
            command = [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-Command",
                "Get-HotFix | Select-Object -ExpandProperty HotFixID"
            ]
            result = subprocess.check_output(command)
            return result.decode()

        except Exception as e:
            return f"Error checking installed patches: {str(e)}"

    def get_parameters(self):
        return {"type": "object", "properties": {}}


class CheckAvailablePatchesTool(Tool):
    def __init__(self):
        super().__init__(
            name="check_available_patches",
            description="Check Microsoft Update servers for available patches"
        )

    def execute(self) -> str:
        try:
            ps_script = """
            Set-ExecutionPolicy Bypass -Scope Process -Force;
            Install-PackageProvider -Name NuGet -MinimumVersion 2.8.5.201 -Force;
            Install-Module PSWindowsUpdate -Force -Confirm:$false;
            Import-Module PSWindowsUpdate;
            Get-WindowsUpdate -MicrosoftUpdate
            """

            command = [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-Command",
                ps_script
            ]

            result = subprocess.check_output(command)
            return result.decode()

        except Exception as e:
            return f"Error checking available patches: {str(e)}"

    def get_parameters(self):
        return {"type": "object", "properties": {}}


class InstallMissingPatchesTool(Tool):
    def __init__(self):
        super().__init__(
            name="install_missing_patches",
            description="Install all missing Windows updates"
        )

    def execute(self) -> str:
        try:
            ps_script = """
            Set-ExecutionPolicy Bypass -Scope Process -Force;
            Import-Module PSWindowsUpdate;
            Install-WindowsUpdate -MicrosoftUpdate -AcceptAll -IgnoreReboot
            """

            command = [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy", "Bypass",
                "-Command",
                ps_script
            ]

            subprocess.Popen(command)

            return "Patch installation started successfully. A reboot may be required."

        except Exception as e:
            return f"Error installing patches: {str(e)}"

    def get_parameters(self):
        return {"type": "object", "properties": {}}


# =====================================================
# 3️⃣ PATCHING AGENTS
# =====================================================

check_agent = Agent(
    name="Installed Patch Checker",
    role="Check currently installed Windows patches",
    model=grok_model,
    tools=[CheckInstalledPatchesTool()],
    instructions=[
        "Use check_installed_patches tool.",
        "Return a clean summarized list of installed HotFix IDs."
    ]
)

verify_agent = Agent(
    name="Patch Verification Agent",
    role="Verify available patches from Microsoft Update",
    model=grok_model,
    tools=[CheckAvailablePatchesTool()],
    instructions=[
        "Use check_available_patches tool.",
        "Summarize missing updates clearly.",
        "Ignore verbose PowerShell noise."
    ]
)

install_agent = Agent(
    name="Patch Installer Agent",
    role="Install missing Windows patches",
    model=grok_model,
    tools=[InstallMissingPatchesTool()],
    instructions=[
        "Install updates only after confirmation.",
        "Warn user that reboot may be required."
    ]
)

# =====================================================
# 4️⃣ MASTER ORCHESTRATION AGENT
# =====================================================

patch_manager_agent = Agent(
    name="Autonomous Windows Patch Manager",
    team=[check_agent, verify_agent, install_agent],
    model=grok_model,
    instructions=[

        "You manage the Windows patch lifecycle.",

        "When user asks to check or start patching:",

        "Step 1: Call Installed Patch Checker.",
        "Step 2: Call Patch Verification Agent.",
        "Step 3: Summarize missing patches.",

        "Then ask EXACTLY:",
        "'Do you want me to install the missing patches?'",

        "CONFIRMATION LOGIC:",
        "- If user replies Yes/y, call Patch Installer Agent.",
        "- If user replies No/n, end politely.",
        "- NEVER treat Yes/No as new task.",

        "After installation, confirm completion.",
        "Always act based on the last pending question."
    ],
    show_tool_calls=True
)

# =====================================================
# 5️⃣ INTERACTIVE LOOP
# =====================================================

if __name__ == "__main__":
    print("🛡️ Autonomous Windows Patch Manager")
    print("⚠️  Run this script as Administrator.")
    print("Type 'exit' to stop.\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() in ("exit", "quit"):
            break

        response = patch_manager_agent.print_response(user_input)
        print(response)
