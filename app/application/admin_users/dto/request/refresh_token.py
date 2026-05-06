from pydantic import BaseModel, Field

class RefreshTokenDTO(BaseModel):
    """DTO for refreshing an access token."""
    
    refresh_token: str = Field(
        ...,
        max_length=4096,
        description="The refresh token previously issued by the login endpoint",
        example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    )
