
import streamlit as st

from storage.user_manager import (
    create_user,
    authenticate_user
)


def render_authentication():
    if st.session_state.get("authenticated"):
        return True

    st.title("ResearchAssistance")
    st.caption("Intelligent Multi-Source Research Assistant")

    st.subheader("Welcome")

    login_tab, signup_tab = st.tabs([
        "Login",
        "Sign Up"
    ])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True
            )

        if submitted:
            try:
                user = authenticate_user(email, password)

                if user:
                    st.session_state["user"] = user
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

            except Exception as error:
                st.error(f"Login failed: {error}")

    with signup_tab:
        with st.form("signup_form"):
            email = st.text_input(
                "Email address",
                key="signup_email"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="signup_password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account",
                type="primary",
                use_container_width=True
            )

        if submitted:
            try:
                if password != confirm_password:
                    raise ValueError("Passwords do not match.")

                user = create_user(email, password)

                st.session_state["user"] = user
                st.session_state["authenticated"] = True

                st.success("Account created successfully.")
                st.rerun()

            except ValueError as error:
                st.error(str(error))

            except Exception as error:
                st.error(f"Registration failed: {error}")

    return False


def render_account_controls():
    user = st.session_state.get("user")

    if not user:
        return

    with st.sidebar:
        st.write("### Account")
        st.write(user["email"])

        if st.button(
            "Logout",
            use_container_width=True
        ):
            for key in list(st.session_state.keys()):
                del st.session_state[key]

            st.rerun()
