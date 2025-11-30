from sqlalchemy.orm import Session
from core.config import settings

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_community.chat_models import ChatOllama
from core.prompts import STORY_PROMPT   # json_structure not needed unless you use it
from models.story import Story, StoryNode
from core.models import StoryLLMResponse, StoryNodeLLM

from dotenv import load_dotenv
class StoryGenerator:

    @classmethod
    def _get_llm(cls):
        return ChatOllama(
            model="tinyllama",   # ✔️ match Ollama model name
            temperature=0.7
        )

    @classmethod
    def generate_story(cls, db: Session, session_id: str, theme: str = "romance") -> Story:
        llm = cls._get_llm()

        story_parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)

        # Correct prompt handling
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", STORY_PROMPT),
                ("human", "Create the story with this theme: {theme}."),
            ]
        ).partial(
            format_instructions=story_parser.get_format_instructions(),
            theme=theme
        )

        # Invoke model
        raw_response = llm.invoke(prompt.invoke({}))
        response_text = raw_response.content if hasattr(raw_response, "content") else raw_response

        story_structure = story_parser.parse(response_text)

        # Save story
        story_db = Story(
            title=story_structure.title,
            session_id=session_id
        )
        db.add(story_db)
        db.flush()

        # Process root
        root_node_data = story_structure.rootNode
        if isinstance(root_node_data, dict):
            root_node_data = StoryNodeLLM.model_validate(root_node_data)

        cls._process_story_node(db, story_db.id, root_node_data, is_root=True)

        db.commit()
        return story_db

    @classmethod
    def _process_story_node(cls, db: Session, story_id: int, node_data: StoryNodeLLM, is_root: bool = False) -> StoryNode:
        node = StoryNode(
            story_id=story_id,
            content=node_data.content,
            is_root=is_root,
            is_ending=node_data.isEnding,
            is_winning=node_data.isWinningEnding,
            options=[]
        )
        db.add(node)
        db.flush()

        options_list = []

        if node_data.options:
            for option in node_data.options:
                next_node_data = option.nextNode

                if isinstance(next_node_data, dict):
                    next_node_data = StoryNodeLLM.model_validate(next_node_data)

                child_node = cls._process_story_node(
                    db, story_id, next_node_data, is_root=False
                )

                options_list.append({
                    "text": option.text,
                    "node_id": child_node.id
                })

        node.options = options_list
        db.flush()
        return node
