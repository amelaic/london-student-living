def agent_permissions(request):
    user = request.user
    if not user.is_authenticated or not (user.is_agent or user.is_superuser):
        return {}

    return {
        "can_review_documents": (
            user.is_superuser
            or user.has_role("ADMISSION")
            or user.has_role("ADMIN")
        ),
    }