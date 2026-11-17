import os
import json
import urllib.request
import urllib.error

from .config import STATE_FILE


class AuraContextualAssistant:
    """
    Contextual AI Assistant for AURA.
    Provides natural language explanations, accessibility assistance,
    and environmental guidance.

    CRITICAL SAFETY RULE:
    The AI assistant can NEVER override, contradict, or downgrade
    the deterministic safety engine classifications (DANGER/CAUTION).
    """

    def __init__(self, api_key=None, model="gemini-1.5-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.model = model

    def query(self, user_prompt, current_state=None):
        """
        Respond to user query in the context of current AURA perception.

        Parameters
        ----------
        user_prompt : str
        current_state : dict or None

        Returns
        -------
        dict:
            {
                "success": bool,
                "response": str,
                "safety_level": str,
                "source": "external_api" or "local_rule_engine"
            }
        """
        if not user_prompt:
            return {
                "success": False,
                "response": "Please provide a question or command for AURA.",
                "safety_level": "UNKNOWN",
                "source": "local_rule_engine"
            }

        # Retrieve latest telemetry if not provided
        if current_state is None:
            current_state = self._read_current_state()

        overall_safety = current_state.get("overall_safety", "LOW")
        engine_status = current_state.get("engine", "OFFLINE")
        objects = current_state.get("objects", [])

        # Priority Safety Override: If DANGER is active, guarantee priority alert
        danger_objects = [o for o in objects if o.get("risk") == "DANGER"]
        caution_objects = [o for o in objects if o.get("risk") == "CAUTION"]

        # If an external API key is configured, attempt remote model call
        if self.api_key and os.environ.get("GEMINI_API_KEY"):
            try:
                external_resp = self._call_gemini_api(user_prompt, current_state)
                if external_resp:
                    # Enforce safety prefix if danger is active
                    if overall_safety == "DANGER" and "danger" not in external_resp.lower():
                        external_resp = f"⚠️ CRITICAL SAFETY ALERT: A danger condition is active! {external_resp}"
                    return {
                        "success": True,
                        "response": external_resp,
                        "safety_level": overall_safety,
                        "source": "external_api"
                    }
            except Exception as e:
                print(f"[AURA ASSISTANT WARNING] External API failed, using local engine: {e}")

        # Local deterministic contextual response generator
        local_resp = self._generate_local_response(user_prompt, current_state, danger_objects, caution_objects)
        return {
            "success": True,
            "response": local_resp,
            "safety_level": overall_safety,
            "source": "local_rule_engine"
        }

    def _generate_local_response(self, prompt, state, danger_objects, caution_objects):
        p = prompt.lower().strip()
        overall_safety = state.get("overall_safety", "LOW")
        objects = state.get("objects", [])

        # 1. Immediate Danger / Threat queries
        if any(w in p for w in ["danger", "threat", "safe", "hazard", "warning", "emergency"]):
            if overall_safety == "DANGER" and danger_objects:
                details = ", ".join([f"{o.get('class_name')} at {o.get('distance')}m ({o.get('position')})" for o in danger_objects])
                return f"⚠️ DANGER DETECTED: {details}. Please pause and step back."
            elif overall_safety == "CAUTION" and caution_objects:
                details = ", ".join([f"{o.get('class_name')} at {o.get('distance')}m ({o.get('position')})" for o in caution_objects])
                return f"⚠️ CAUTION ADVISED: {details}. Approach with care."
            else:
                return "The surrounding environment is currently evaluated as SAFE. No immediate hazards detected."

        # 2. Objects around / ahead query
        if any(w in p for w in ["what's around", "what is around", "what do you see", "describe", "look"]):
            if not objects:
                return "No objects are currently detected in the camera view."
            descriptions = [f"{o.get('class_name')} ({o.get('distance', '?')}m {o.get('position', '').lower()})" for o in objects[:4]]
            return f"Currently detected: {', '.join(descriptions)}. Overall safety: {overall_safety}."

        # 3. Status queries
        if any(w in p for w in ["status", "system", "health", "how are you"]):
            engine = state.get("engine", "OFFLINE")
            count = len(objects)
            return f"AURA System is {engine}. Tracking {count} objects. Overall safety is {overall_safety}."

        # 4. Sign language questions
        if any(w in p for w in ["sign", "sign language", "isl"]):
            return (
                "AURA supports Indian Sign Language (ISL) isolated signs and fingerspelling (A-Z, Hello, Yes, Stop, Water, Help). "
                "Use the sign language video feed or text-to-sign tool to practice."
            )

        # 5. Default contextual guidance
        if overall_safety == "DANGER":
            return f"⚠️ Notice: A DANGER condition is active in front of you. Please check your immediate path."
        return f"AURA Assistant online. I am monitoring your environment. Overall status: {overall_safety}."

    def _read_current_state(self):
        try:
            if os.path.exists(STATE_FILE):
                with open(STATE_FILE, "r") as f:
                    return json.load(f)
        except Exception:
            pass
        return {"engine": "OFFLINE", "overall_safety": "LOW", "objects": []}

    def _call_gemini_api(self, prompt, state):
        # Implementation using standard library urllib to avoid extra package dependencies
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        system_instruction = (
            "You are AURA, an AI Universal Reality Assistant for visually and speech-impaired individuals. "
            f"CURRENT ENVIRONMENTAL PERCEPTION:\n"
            f"Overall Safety Level: {state.get('overall_safety', 'LOW')}\n"
            f"Detected Objects: {json.dumps(state.get('objects', []))}\n"
            "Rules: You must never claim a dangerous situation is safe. Be concise, direct, and supportive."
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": f"{system_instruction}\n\nUser Question: {prompt}"}
                    ]
                }
            ]
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(req, timeout=5.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates", [])
            if candidates:
                return candidates[0]["content"]["parts"][0]["text"].strip()
        return None


# Global assistant instance
assistant = AuraContextualAssistant()
