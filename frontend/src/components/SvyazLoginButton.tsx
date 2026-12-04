const ENTER_URL = "http://localhost:3000/enter/poteryashki";

const SvyazLoginButton = () => {
  return (
    <a
      href={ENTER_URL}
      className="block w-full rounded border border-green-600 p-2 text-center text-sm text-green-700 hover:bg-green-50"
    >
      Войти с помощью Связь ID
    </a>
  );
};

export default SvyazLoginButton;
