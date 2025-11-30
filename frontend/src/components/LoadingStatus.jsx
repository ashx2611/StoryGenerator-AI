function LoadingStatus({theme}){
    return <div className="loading-container">
        <h2>Generating your {theme}</h2>

        <div className="loading-animation">
            <div className="spinner"></div>
        </div>

        <p className="loading-info">
            This may take a few moments. Please do not close or refresh the page.
        </p>
    </div>
}

export default LoadingStatus;