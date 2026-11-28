from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class Assignment(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    post: Code
    observer: Code
    active: bool = True


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    relay: Code
    minimum_observers: int = Field(ge=1, le=12)
    roster: list[Assignment] = Field(min_length=2, max_length=24)
    withdrawal_posts: list[Code] = Field(min_length=2, max_length=2)

    @model_validator(mode="after")
    def coherent_roster(self):
        roster = {assignment.post: assignment.active for assignment in self.roster}
        if len(roster) != len(self.roster):
            raise ValueError("岗位编号必须唯一")
        if len({assignment.observer for assignment in self.roster}) != len(self.roster):
            raise ValueError("每名观测员在同一个接力点只能安排一个岗位")
        if len(set(self.withdrawal_posts)) != 2:
            raise ValueError("两份撤班申请必须对应不同岗位")
        if not all(roster.get(post) for post in self.withdrawal_posts):
            raise ValueError("撤班申请必须对应当前在岗的岗位")
        if sum(roster.values()) < self.minimum_observers:
            raise ValueError("起始班表低于最低在岗人数")
        return self
