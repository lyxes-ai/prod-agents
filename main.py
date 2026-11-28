from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()
prompt = ChatPromptTemplate.from_template(
    template="You are content generator, generate tagline for this {topic} for this {audience}"
)

model = ChatOpenAI(model="gpt-5.4-mini-2026-03-17", temperature=0.7)

parser = StrOutputParser()


def agent(topic: str, audience: str):
    chain = prompt | model | parser
    response = chain.invoke(input={"topic": topic, "audience": audience})
    return response


if __name__ == "__main__":
    agent(topic="AI", audience="developers")
