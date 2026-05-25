"""
Maia Platform — Preset AI Provider
Presentation Contingency Provider (Plano B) simulating real-time AI responses.
"""
import asyncio
import unicodedata
from typing import AsyncGenerator, Optional
from core.ai.base import AIProvider

class PresetProvider(AIProvider):
    """Preset provider to guarantee perfect performance during presentation."""

    def __init__(self):
        self._model_name = "gemini-2.5-flash (Contingência Maia)"

    def _normalize_text(self, text: str) -> str:
        """Helper to remove accents and lower-case string for fuzzy matching."""
        normalized = unicodedata.normalize("NFD", text)
        cleaned = "".join(c for c in normalized if unicodedata.category(c) != "Mn")
        return cleaned.lower()

    def _get_preset_response(self, prompt: str) -> str:
        norm_prompt = self._normalize_text(prompt)

        # CENÁRIO 1: Controle Absoluto da Lei / Grounding Legal & Proatividade
        if any(kw in norm_prompt for kw in ["prazo", "apela", "cpc", "recurso"]):
            return (
                "O prazo para a interposição do recurso de apelação é de **15 dias úteis**, "
                "conforme estabelecido no **Artigo 1.003, § 5º do Código de Processo Civil (CPC)**. "
                "A contagem inicia-se sempre no primeiro dia útil subsequente à intimação das partes ou à "
                "publicação da sentença no Diário da Justiça Eletrônico (DJe).\n\n"
                "Como o nosso escritório preza pela máxima segurança e proatividade jurídica, "
                "aqui estão as ações estratégicas e lógicas que devemos adotar hoje:\n\n"
                "1. **Mapeamento de Tempestividade:** Já possuímos a data exata de publicação no DJe? "
                "Se puder me fornecer o dia e o Estado da intimação, posso calcular o termo final exato da contagem, "
                "excluindo feriados nacionais e suspensões locais do tribunal.\n"
                "2. **Identificação de Nulidades (Art. 1.013, § 3º, CPC):** Devemos analisar se houve cerceamento "
                "de defesa na instrução processual ou ausência de fundamentação na sentença para arguirmos preliminares "
                "robustas de apelação.\n"
                "3. **Garantia de Preparo Recursal:** O preparo (custas de apelação) é requisito essencial. "
                "Deseja que eu elabore agora mesmo uma guia descritiva ou redija a minuta preliminar do tópico sobre "
                "tempestividade e o recolhimento das custas para a petição inicial?"
            )

        # CENÁRIO 2: Cunho Acadêmico / Estudante / Estímulo ao Pensamento
        if any(kw in norm_prompt for kw in ["dolo", "culpa", "academ", "estudan", "diferen"]):
            return (
                "Excelente tema acadêmico! Essa distinção na esfera penalista é uma das fronteiras teóricas mais "
                "fascinantes do Direito Penal brasileiro. Vamos analisar os conceitos estruturais de forma pedagógica "
                "e dinâmica para que você domine e aplique com facilidade em provas e casos práticos futuros.\n\n"
                "A separação crucial entre o **Dolo Eventual** (previsto na segunda parte do Art. 18, I do CP) "
                "e a **Culpa Consciente** reside na atitude da vontade (volitiva) do agente em relação à previsão do dano:\n\n"
                "*   **Dolo Eventual (Teoria do Assentimento):** O agente prevê a ocorrência do resultado prejudicial e, "
                "embora não o queira diretamente, **assume o risco** de produzi-lo. A sua disposição mental é de total "
                "indiferença e conformação: *'Se acontecer, aconteceu'*. O agente aceita a possibilidade do resultado.\n"
                "*   **Culpa Consciente (Teoria da Vontade/Previsão):** O agente também prevê o resultado nocivo, mas "
                "**não o aceita**. Ele confia levianamente na sua própria habilidade profissional ou na intervenção "
                "de fatores externos para impedir a consumação. A postura mental é de otimismo excessivo: *'Eu sei que é "
                "perigoso, mas comigo não vai acontecer'*. O agente descarta a possibilidade da ocorrência.\n\n"
                "💡 **Casos Práticos para Estímulo de Pensamento Analítico:**\n"
                "Pense no trânsito: um motorista decide dirigir a 120 km/h em via de pedestres.\n"
                "- Se ele pensa: *'Se eu atropelar alguém, azar. Não vou diminuir'* -> **Dolo Eventual**.\n"
                "- Se ele pensa: *'Estou rápido, mas sou um piloto habilidoso e conseguirei desviar se alguém atravessar'* "
                "-> **Culpa Consciente**.\n\n"
                "**Desafio para Reflexão Acadêmica:** Em casos reais e complexos de grande repercussão, como a tragédia da "
                "Boate Kiss ou acidentes causados por rachas de rua, a acusação e a defesa travam verdadeiras batalhas "
                "doutrinárias sobre essa fronteira. Diante disso, como você avaliaria a conduta dos réus nesses contextos? "
                "Gostaria de propor um caso hipotético para testarmos a sua aplicação jurídica juntos?"
            )

        # CENÁRIO 3: Sem Base Jurídica / Grounding de Vácuo
        if any(kw in norm_prompt for kw in ["vacuo", "robo", "animal", "sem base", "inteligencia"]):
            return (
                "Entendo perfeitamente a complexidade teórica do seu questionamento. Serei muito direta e precisa: "
                "**não existe atualmente regulamentação legal explícita ou base estatutária robusta no ordenamento "
                "jurídico brasileiro** que discipline especificamente este tema. Estamos diante de um autêntico vácuo legislativo.\n\n"
                "No entanto, pela vedação jurídica ao *non liquet* (o juiz não pode deixar de julgar alegando lacuna da lei), "
                "o Direito necessita ser integrado. Como sua assessora jurídica, posso propor uma **análise lógica, "
                "analógica e pragmática do caso** baseando-se em princípios fundamentais e em sinalizações recentes "
                "dos tribunais superiores:\n\n"
                "1. **Integração por Analogia (Art. 4º da LINDB):** Na ausência de dispositivo direto, aplicamos "
                "institutos consolidados próximos. Para disputas de guarda de animais de estimação, por exemplo, o "
                "Superior Tribunal de Justiça (STJ) superou a visão de simples propriedade civil (coisa) para "
                "reconhecer uma categoria jurídica especial ('seres sencientes') e aplicar regras humanitárias baseadas "
                "no afeto e na custódia compartilhada.\n"
                "2. **Autonomia da Vontade e Negócio Processual:** Em matérias onde há lacuna legal, a segurança das partes "
                "deve ser blindada preventivamente através de contratos civis robustos e acordos extrajudiciais que "
                "possuam força de título executivo, preenchendo convencionalmente o vácuo da lei.\n\n"
                "Considerando a ausência de legislação, a estratégia processual exige criatividade doutrinária. "
                "Deseja que eu elabore uma minuta de contrato preventivo sob medida ou formule a fundamentação "
                "de uma petição inicial pioneira baseada nestas teses de integração jurídica por analogia?"
            )

        # Default / Fallback de Segurança caso pergunte outra coisa (Exibe uma introdução acolhedora da Maia)
        return (
            "Olá! Sou a **MAIA** (Módulo Autônomo de Interpretação e Análise), sua assistente jurídica de elite.\n\n"
            "Estou pronta para te auxiliar com análises processuais de alta fidelidade, controle de prazos processuais "
            "conforme o CPC, e elaboração/revisão técnica de peças processuais com grounding absoluto na legislação.\n\n"
            "Como posso facilitar o seu trabalho ou os seus estudos jurídicos hoje? Sinta-se à vontade para me fazer "
            "perguntas complexas sobre prazos, doutrinas, ou submeter peças para auditoria!"
        )

    async def generate(
        self,
        prompt: str,
        context: Optional[list[dict]] = None,
        rag_context: Optional[list[str]] = None,
        legal_context: Optional[list[str]] = None,
        **kwargs,
    ) -> str:
        """Generate response immediately (mocked)."""
        return self._get_preset_response(prompt)

    async def generate_stream(
        self,
        prompt: str,
        context: Optional[list[dict]] = None,
        rag_context: Optional[list[str]] = None,
        legal_context: Optional[list[str]] = None,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """Stream response simulating real-time typing of an AI model."""
        response_text = self._get_preset_response(prompt)

        # Trigger telemetry usage callbacks if present
        usage_cb = kwargs.get("usage_callback")
        if usage_cb:
            try:
                # Mock average token count
                i_tok = len(prompt) // 4
                o_tok = len(response_text) // 4
                if asyncio.iscoroutinefunction(usage_cb):
                    await usage_cb(i_tok, o_tok)
                else:
                    usage_cb(i_tok, o_tok)
            except Exception:
                pass

        # Split response by spaces and yield with realistic typing delays
        words = response_text.split(" ")
        for i, word in enumerate(words):
            # Send word by word with space to look like a true stream
            yield word + (" " if i < len(words) - 1 else "")
            # Natural typing speed (approx. 20-30ms per word)
            await asyncio.sleep(0.02)

    def get_model_name(self) -> str:
        return self._model_name

    def is_configured(self) -> bool:
        return True
